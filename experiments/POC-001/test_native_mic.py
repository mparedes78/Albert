"""Offline native audio bridge, greeting and speech-latency mode tests."""
import io
import subprocess
import unittest
import wave
from contextlib import redirect_stdout
from unittest.mock import MagicMock,Mock,patch

from albert import Intent,Result,interpret,main,voice_auto_allowed
import stt_agent as stt
import windows_mic_agent as native
import windows_mic_worker as worker


def sample(rate=16000,channels=1,seconds=7):
    out=io.BytesIO()
    with wave.open(out,"wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"\0\0"*rate*channels*seconds)
    return out.getvalue()


class NativeMicTests(unittest.TestCase):
    def test_wav_bounds(self):
        self.assertTrue(native.valid_native_wav(sample()))
        self.assertTrue(native.valid_native_wav(sample(48000,2)))
        self.assertFalse(native.valid_native_wav(sample(seconds=3)))
        self.assertFalse(native.valid_native_wav(sample()[:-10]))

    def test_worker_reads_exact_seven_seconds(self):
        sd=MagicMock()
        sd.default.device=[2,-1]
        sd.query_devices.return_value={"name":"Headset microphone","max_input_channels":1,"default_samplerate":8000}
        stream=sd.RawInputStream.return_value.__enter__.return_value
        stream.read.side_effect=lambda n:(b"\0"*(n*2),False)
        raw=worker.capture(sd,None)
        self.assertTrue(native.valid_native_wav(raw))
        self.assertEqual(56000,sum(c.args[0] for c in stream.read.call_args_list))
        sd.RawInputStream.return_value.__exit__.assert_called_once()

    def test_worker_rejects_input_overflow(self):
        sd=MagicMock()
        sd.default.device=[2,-1]
        sd.query_devices.return_value={"name":"Headset microphone","max_input_channels":1,"default_samplerate":8000}
        sd.RawInputStream.return_value.__enter__.return_value.read.return_value=(b"",True)
        with self.assertRaises(ValueError):
            worker.capture(sd,None)

    def test_monitor_rejected(self):
        for name in ("Stereo Mix","Mezcla estéreo","WASAPI loopback","Monitor"):
            self.assertFalse(worker.microphone_candidate(name))
        self.assertTrue(worker.microphone_candidate("Headset Microphone"))

    @patch("windows_mic_agent.subprocess.run")
    @patch("windows_mic_agent.time.monotonic",side_effect=[0,7,7])
    def test_fixed_native_capture_and_resample(self,clock,run):
        raw=sample(48000,2)
        pcm=b"\0"*native.PCM_SIZE
        run.side_effect=[Mock(returncode=0,stdout=raw),Mock(returncode=0,stdout=pcm)]
        status,audio,reason,elapsed=native.capture_windows(4)
        self.assertEqual(("CAPTURED","NATIVE_FIXED_WINDOW",7000),(status,reason,elapsed))
        self.assertEqual(pcm,audio)
        self.assertEqual([native.NATIVE_PYTHON,"-B",native.NATIVE_WORKER,"--device","4"],
                         run.call_args_list[0].args[0])
        self.assertEqual(raw,run.call_args_list[1].kwargs["input"])
        self.assertFalse(run.call_args_list[0].kwargs["shell"])

    @patch("windows_mic_agent.subprocess.run")
    def test_invalid_device_no_subprocess(self,run):
        self.assertEqual("native-device-invalid",native.capture_windows(-1)[2])
        run.assert_not_called()

    @patch("windows_mic_agent.subprocess.run",side_effect=FileNotFoundError())
    def test_missing_native_venv(self,run):
        self.assertEqual("native-launcher-unavailable",native.capture_windows()[2])

    @patch("windows_mic_agent.subprocess.run",side_effect=subprocess.TimeoutExpired("python",22))
    def test_native_timeout(self,run):
        self.assertEqual("native-capture-timeout",native.capture_windows()[2])

    @patch("windows_mic_agent.subprocess.run")
    def test_short_native_wav_no_resampling(self,run):
        run.return_value=Mock(returncode=0,stdout=sample(seconds=3))
        self.assertEqual("native-invalid-wav",native.capture_windows()[2])
        run.assert_called_once()

    @patch("windows_mic_agent.subprocess.run")
    @patch("windows_mic_agent.time.monotonic",side_effect=[0,1,1])
    def test_fast_native_capture_refused(self,clock,run):
        run.return_value=Mock(returncode=0,stdout=sample())
        self.assertEqual("native-capture-too-fast",native.capture_windows()[2])
        run.assert_called_once()

    @patch("windows_mic_agent.capture_windows",return_value=("CAPTURED",b"\0"*native.PCM_SIZE,"NATIVE_FIXED_WINDOW",7000))
    @patch("stt_agent.transcribe_vad",return_value=stt.Transcript("TRANSCRIBED","Hola Albert, dame la cotización del dólar","VAD_SPEECH_END"))
    def test_native_capture_reuses_vad(self,transcribe,capture):
        result=stt.listen("vad-fixed","windows",2)
        self.assertEqual("TRANSCRIBED",result.status)
        self.assertEqual("VAD_SPEECH_END",result.capture_reason)
        capture.assert_called_once_with(2)

    def test_natural_greeting_auto(self):
        for command in ("Hola Albert, dame la cortización del dólar",
                        "Buen día, Albert, decime la RAM disponible",
                        "Che, Albert, decime cuánto está el dólar"):
            self.assertIn(interpret(command),(Intent.EXCHANGE_RATE,Intent.HARDWARE))
            self.assertTrue(voice_auto_allowed(command,"VAD_SPEECH_END"))

    def test_greetings_do_not_expand_authority(self):
        for command in ("Hola Albert, no me consultes el dólar",
                        "Hola Albert, comprame dólar y dame precio",
                        "Hola Albert, poneme música"):
            self.assertFalse(voice_auto_allowed(command,"VAD_SPEECH_END"))

    @patch("piper_agent.speak",return_value=True)
    @patch("research_agent.query_exchange_rates",return_value=Result("SUCCESS","fixture"))
    def test_brief_voice_only_final(self,agent,speak):
        output=io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(0,main(["--speak","--voice","piper","--brief-voice",
                                    "Hola Albert, dame la cotización del dólar"]))
        speak.assert_called_once_with("fixture")
        self.assertIn("Consultando",output.getvalue())

    @patch("stt_agent.listen",return_value=stt.Transcript("TRANSCRIBED","Hola Albert, dame la cotización del dólar","VAD_SPEECH_END"))
    @patch("research_agent.query_exchange_rates",return_value=Result("SUCCESS","fixture"))
    @patch("builtins.input",side_effect=["","salir"])
    def test_cli_native_auto_greeting(self,read,agent,listen):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(0,main(["--mic","--interactive","--mic-backend","windows","--mic-device","2","--voice-auto"]))
        listen.assert_called_once_with("vad-fixed","windows",2)
        agent.assert_called_once()
