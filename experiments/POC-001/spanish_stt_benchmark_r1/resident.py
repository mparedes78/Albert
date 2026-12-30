"""Bounded line protocol for a single isolated STT worker."""
import json
import os
from pathlib import Path
import select
import subprocess
import time

HERE = Path(__file__).resolve().parent
PYTHON = Path.home() / "AlbertIQ/runtime/parakeet/venv/bin/python"

class Resident:
    def __init__(self, engine):
        self.engine=engine
        self.proc=None
        self.buffer=bytearray()

    def __enter__(self):
        self.proc=subprocess.Popen([str(PYTHON),"-B",str(HERE/"worker.py"),self.engine],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=None,bufsize=0,
            env={**os.environ,"OMP_NUM_THREADS":"4","OPENBLAS_NUM_THREADS":"4"})
        try:
            self.metadata=self.receive("READY",120)["metadata"]
            return self
        except BaseException:
            self.close()
            raise

    def receive(self,event,timeout=45):
        deadline=time.monotonic()+timeout
        fd=self.proc.stdout.fileno()
        while b"\n" not in self.buffer:
            remaining=deadline-time.monotonic()
            if remaining<=0 or not select.select([fd],[],[],remaining)[0]:
                raise TimeoutError(f"{self.engine} response timeout")
            data=os.read(fd,65536)
            if not data:
                raise RuntimeError(f"{self.engine} worker exited")
            self.buffer.extend(data)
            if len(self.buffer)>65536:
                raise ValueError("Worker response too large")
        line,_,tail=self.buffer.partition(b"\n")
        self.buffer=bytearray(tail)
        data=json.loads(line)
        if data.get("event")!=event:
            raise ValueError(f"Unexpected {self.engine} response")
        return data

    def send(self,request,event):
        data=json.dumps(request).encode()+b"\n"
        # Use a bounded nonblocking pipe write, including on stalled worker.
        fd=self.proc.stdin.fileno()
        os.set_blocking(fd,False)
        deadline=time.monotonic()+15
        offset=0
        while offset<len(data):
            left=deadline-time.monotonic()
            if left<=0 or not select.select([],[fd],[],left)[1]:
                raise TimeoutError(f"{self.engine} request timeout")
            try:
                offset+=os.write(fd,data[offset:])
            except BlockingIOError:
                continue
        return self.receive(event)

    def close(self):
        if self.proc is not None:
            if self.proc.poll() is None:
                self.proc.kill()
                self.proc.wait(timeout=3)
            self.proc.stdin.close()
            self.proc.stdout.close()

    def __exit__(self,*_):
        self.close()
