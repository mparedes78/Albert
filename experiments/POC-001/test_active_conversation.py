"""Offline active-listening policy, expiry, local privacy and endpoint bounds."""
import unittest
from unittest.mock import Mock,patch

from albert import Intent,Result
from active_conversation import run_active,addressed
from conversation_core import Conversation,Plan
from parakeet_agent import ParakeetTranscript
from test_voice_conversation import audio,reply
from windows_endpoint_worker import ContinuousEndpoint
from windows_endpoint_agent import capture_windows_endpoint


class ActiveDialogueTests(unittest.TestCase):
    def run_fixture(self,heard,model,executor=None,now=None,speaker=None):
        now=now if now is not None else [0]
        session=Conversation(model,executor or Mock(),clock=lambda:now[0])
        items=iter(heard)
        output=[]
        windows=[]
        def listener(seconds,ready):
            windows.append(seconds)
            item=next(items)
            ready(0)
            if isinstance(item,tuple):
                now[0]=item[0]
                return item[1]
            return item
        result=run_active(session,listener,clock=lambda:now[0],emit=output.append,speaker=speaker)
        return result,session,output,windows

    def test_address_preserves_literal_query(self):
        self.assertEqual(addressed("Hola Albert, buscame Queen."),"buscame Queen.")
        self.assertIsNone(addressed("hablamos de Albert ayer"))
        self.assertIsNone(addressed("Hola Alberto"))
        self.assertEqual(addressed("Albert"),"")

    def test_ambient_ignored_and_contextual_followup_confirmed(self):
        model=Mock(side_effect=[reply("CLARIFY","¿Qué artista?"),reply("PROPOSE",intent="media.search",query="Queen")])
        execute=Mock(return_value=Result("SUCCESS","fixture"))
        result,session,output,windows=self.run_fixture([
            audio("private ambient conversation"),audio("Albert, quiero música"),
            audio("Queen"),audio("Albert confirmo"),audio("Albert deja de escuchar")],model,execute)
        self.assertEqual(result,0)
        self.assertEqual(windows,[60,60,30,20,60])
        execute.assert_called_once_with(Plan(Intent.MEDIA_SEARCH,"Queen"))
        self.assertNotIn("private ambient conversation"," ".join(output))
        self.assertEqual(model.call_count,2)

    def test_ambient_yes_does_not_dispatch(self):
        model=Mock(return_value=reply("PROPOSE",intent="media.search",query="Queen"))
        _,session,_,_=self.run_fixture([audio("Albert, música de Queen"),audio("Sí"),audio("Albert deja de escuchar")],model)
        session.executor.assert_not_called()

    def test_ambiguous_addressed_confirmation_does_not_dispatch(self):
        model=Mock(return_value=reply("PROPOSE",intent="media.search",query="Queen"))
        _,session,_,_=self.run_fixture([audio("Albert, música de Queen"),audio("Albert sí pero Beatles"),audio("Albert deja de escuchar")],model)
        session.executor.assert_not_called()

    def test_expiration_at_capture_completion(self):
        model=Mock(return_value=reply("PROPOSE",intent="media.search",query="Queen"))
        _,session,_,_=self.run_fixture([audio("Albert, música de Queen"),(21,audio("Albert confirmo")),audio("Albert deja de escuchar")],model)
        session.executor.assert_not_called()

    def test_followup_expiry_discards_stale_request(self):
        model=Mock(side_effect=[reply("CLARIFY","¿Qué artista?"),reply("CHAT","Hola")])
        _,session,output,_=self.run_fixture([audio("Albert, quiero música"),(31,audio("private ambient")),audio("Albert hola"),audio("Albert deja de escuchar")],model)
        self.assertEqual(model.call_count,2)
        self.assertNotIn("private ambient"," ".join(output))
        self.assertNotIn("private ambient",str(session.history))
        self.assertFalse(session.chain)

    def test_idle_timeout_rearms_without_keyboard(self):
        model=Mock(return_value=reply("CHAT","Hola"))
        result,_,_,windows=self.run_fixture([ParakeetTranscript("IDLE_TIMEOUT"),audio("Albert hola"),
            ParakeetTranscript("IDLE_TIMEOUT"),audio("Albert deja de escuchar")],model)
        self.assertEqual(result,0)
        self.assertEqual(windows,[60,60,30,60])

    def test_transient_capture_error_recovers_once(self):
        err=ParakeetTranscript("CAPTURE_FAILED",capture_reason="native-capture-overflow")
        model=Mock(return_value=reply("CHAT","Hola"))
        result,_,output,_=self.run_fixture([err,audio("Albert hola"),audio("Albert deja de escuchar")],model)
        self.assertEqual(result,0)
        self.assertTrue(any("Rearmando una vez" in line for line in output))

    def test_repeated_error_stops_and_pending_revoked(self):
        err=ParakeetTranscript("CAPTURE_FAILED",capture_reason="native-capture-read-portaudio")
        model=Mock(return_value=reply("PROPOSE",intent="media.search",query="Queen"))
        result,session,_,_=self.run_fixture([audio("Albert música de Queen"),err,err],model)
        self.assertEqual(result,2)
        self.assertIsNone(session.pending)
        session.executor.assert_not_called()

    def test_truncated_confirmation_revokes(self):
        model=Mock(return_value=reply("PROPOSE",intent="media.search",query="Queen"))
        _,session,_,_=self.run_fixture([audio("Albert música de Queen"),
            audio("Albert confirmo",reason="MAX_DURATION"),audio("Albert deja de escuchar")],model)
        session.executor.assert_not_called()

    def test_speech_finishes_before_next_capture(self):
        events=[]
        model=Mock(return_value=reply("CHAT","Hola"))
        session=Conversation(model,Mock())
        items=iter([audio("Albert hola"),audio("Albert deja de escuchar")])
        def listener(idle,ready):
            events.append("capture")
            return next(items)
        def speak(text):
            events.append("speak")
            return True
        self.assertEqual(run_active(session,listener,speaker=speak,emit=Mock()),0)
        self.assertEqual(events,["capture","speak","capture"])

    def test_failed_confirmation_playback_does_not_execute(self):
        model=Mock(return_value=reply("PROPOSE",intent="media.search",query="Queen"))
        _,session,_,_=self.run_fixture([audio("Albert música de Queen"),audio("no"),audio("Albert deja de escuchar")],model,speaker=Mock(return_value=False))
        session.executor.assert_not_called()

    def test_short_idle_endpoint(self):
        e=ContinuousEndpoint(1)
        for _ in range(50):
            e.feed(bytes(640))
        self.assertEqual(e.reason,"IDLE_TIMEOUT")
        with self.assertRaises(ValueError):
            ContinuousEndpoint(0)

    @patch("windows_endpoint_agent.subprocess.Popen")
    def test_invalid_idle_bound_does_not_open_mic(self,popen):
        self.assertEqual(capture_windows_endpoint(continuous=True,idle_seconds=61)[0],"CAPTURE_FAILED")
        self.assertEqual(capture_windows_endpoint(continuous=False,idle_seconds=1)[0],"CAPTURE_FAILED")
        popen.assert_not_called()

    @patch("windows_endpoint_agent.capture_windows_endpoint",return_value=("IDLE_TIMEOUT",None,"IDLE_TIMEOUT",1000,0))
    def test_idle_window_passes_through_adapter(self,capture):
        from parakeet_agent import listen
        cb=Mock()
        result=listen(adaptive=True,continuous=True,on_ready=cb,idle_seconds=20)
        self.assertEqual(result.status,"IDLE_TIMEOUT")
        capture.assert_called_once_with(None,continuous=True,on_ready=cb,idle_seconds=20)

    def test_confirmation_prompt_requires_address_and_keeps_query(self):
        model=Mock(return_value=reply("PROPOSE",intent="media.search",query="Queen"))
        speaker=Mock(return_value=True)
        self.run_fixture([audio("Albert música de Queen"),audio("Albert confirmo"),
                          audio("Albert deja de escuchar")],model,speaker=speaker)
        spoken=speaker.call_args_list[0].args[0]
        self.assertIn("Queen",spoken)
        self.assertIn("Albert, sí o Albert, no",spoken)

    def test_voice_cancellation_reports_no_dispatch(self):
        model=Mock(return_value=reply("PROPOSE",intent="media.search",query="Queen"))
        speaker=Mock(return_value=True)
        _,session,_,_=self.run_fixture([audio("Albert música de Queen"),audio("sí"),
                          audio("Albert deja de escuchar")],model,speaker=speaker)
        self.assertIn("No ejecuté ninguna acción",speaker.call_args_list[1].args[0])
        session.executor.assert_not_called()

    def test_transport_idle_argument_with_local_stub(self):
        import sys
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            worker=Path(tmp)/"stub.py"
            worker.write_text(
                'import sys; assert sys.argv[-3:]==["--continuous","--idle-seconds","3"]; '
                'print(\'{"event":"READY","startup_discarded_blocks":0}\',flush=True); '
                'print(\'{"reason":"IDLE_TIMEOUT","audio_ms":0,"endpoint_quiet_ms":0}\',flush=True)')
            seen=[]
            with patch("windows_endpoint_agent.NATIVE_PYTHON",sys.executable),patch("windows_endpoint_agent.WORKER",str(worker)):
                result=capture_windows_endpoint(continuous=True,idle_seconds=3,on_ready=seen.append)
            self.assertEqual(result[0],"IDLE_TIMEOUT")
            self.assertEqual(seen,[0])
