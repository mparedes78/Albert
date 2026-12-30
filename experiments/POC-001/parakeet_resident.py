"""Single session-owned local ASR child, bounded request/response over pipes."""
import json
import os
import select
import struct
import subprocess
import time

from parakeet_probe import PYTHON, WORKER, Result
from stt_agent import audio_levels
from stt_worker import RATE, MAX_PCM

TIMEOUT=45
MAX_RESPONSE=8192


class Resident:
    def __init__(self):
        self.proc=None
        self.ready=False
        self.startup_ms=0

    def _read(self,deadline):
        data=bytearray()
        fd=self.proc.stdout.fileno()
        while len(data)<=MAX_RESPONSE:
            timeout=deadline-time.monotonic()
            if timeout<=0 or not select.select([fd],[],[],timeout)[0]:
                raise TimeoutError("worker response deadline")
            chunk=os.read(fd,min(4096,MAX_RESPONSE+1-len(data)))
            if not chunk:
                raise EOFError("worker exited")
            data.extend(chunk)
            if b"\n" in data:
                line,rest=data.split(b"\n",1)
                if rest or len(line)>MAX_RESPONSE:
                    raise ValueError("invalid worker framing")
                return json.loads(line)
        raise ValueError("response oversized")

    def _write(self,data,deadline):
        fd=self.proc.stdin.fileno()
        view=memoryview(data)
        while view:
            timeout=deadline-time.monotonic()
            if timeout<=0 or not select.select([],[fd],[],timeout)[1]:
                raise TimeoutError("worker input deadline")
            try:
                n=os.write(fd,view[:4096])
            except BlockingIOError:
                continue
            if not n:
                raise EOFError("worker pipe closed")
            view=view[n:]

    def __enter__(self):
        start=time.monotonic()
        try:
            self.proc=subprocess.Popen([str(PYTHON),"-B",str(WORKER),"--resident"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,bufsize=0,shell=False,env={**os.environ,"OMP_NUM_THREADS":"4","OPENBLAS_NUM_THREADS":"4"})
            os.set_blocking(self.proc.stdin.fileno(),False)
            data=self._read(start+TIMEOUT)
            if not isinstance(data,dict) or set(data)!={"ready"} or data["ready"] is not True:
                raise ValueError("invalid readiness handshake")
            self.ready=True
        except (OSError,ValueError,EOFError):
            self.close()
        except BaseException:
            self.close()
            raise
        finally:
            self.startup_ms=round((time.monotonic()-start)*1000)
        return self

    def recognize(self,pcm):
        if not isinstance(pcm,bytes) or not RATE*2<=len(pcm)<=MAX_PCM or len(pcm)%2:
            return Result("INVALID_AUDIO")
        if audio_levels(pcm)[0]<10:
            return Result("NO_SPEECH")
        if not self.ready:
            return Result("MODEL_UNAVAILABLE")
        start=time.monotonic()
        try:
            deadline=start+TIMEOUT
            self._write(struct.pack("!I",len(pcm))+pcm,deadline)
            data=self._read(deadline)
            if not isinstance(data,dict) or set(data)!={"text","peak_rss_bytes"}:
                raise ValueError("invalid result")
            text,rss=data["text"],data["peak_rss_bytes"]
            if not isinstance(text,str) or len(text)>512 or not all(c.isprintable() for c in text) or type(rss) is not int or rss<=0:
                raise ValueError("invalid result values")
            return Result("TRANSCRIBED" if any(c.isalpha() for c in text) else "NO_SPEECH",text.strip(),round((time.monotonic()-start)*1000),rss)
        except (OSError,ValueError,EOFError):
            self.close()
            return Result("TRANSCRIPTION_FAILED",elapsed_ms=round((time.monotonic()-start)*1000))

    def close(self):
        self.ready=False
        proc,self.proc=self.proc,None
        if proc is None:
            return
        try:
            proc.stdin.close()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.terminate()
                try:
                    proc.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=2)
        finally:
            proc.stdout.close()

    def __exit__(self,*args):
        self.close()
