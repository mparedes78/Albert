"""H3.3 explicit push-to-talk voice confirmation and synchronous Piper output."""
import argparse
import sys
import time

from conversation_core import Conversation, valid_text
from albert import normalize
from parakeet_agent import listen
from parakeet_resident import Resident
from speech_agent import MAX_TEXT as MAX_SPEECH_TEXT
from voice_format import clean_for_speech


def spoken_message(turn,voice_confirm=False):
    """Preserve the action preview, omitting terminal-only notation."""
    message=" ".join(turn.message.split())
    suffix=" ¿Confirmás? [s/N o corregí el pedido]"
    if turn.kind=="CONFIRM" and message.endswith(suffix):
        preview=message[:-len(suffix)]
        if voice_confirm:
            prefix="Propuesta: Buscar en los resultados públicos de YouTube: "
            if preview.startswith(prefix):
                message="¿Busco "+preview[len(prefix):]+" en YouTube? Decí sí o no."
            else:
                message=preview+" ¿Confirmás?"
        else:
            message=preview+". ¿Confirmás por escrito?"
    message=clean_for_speech(message)
    if not message:
        return "No tengo una respuesta para leer."
    if len(message)>MAX_SPEECH_TEXT:
        # Never truncate a proposal or pretend a partial result is complete.
        return "El detalle completo está en pantalla. Revisalo antes de responder."
    return message


def captured_text(listener,adaptive,metrics,emit):
    """Return a complete valid capture or None; never authorize a request."""
    emit("Albert: Preparando micrófono..." if adaptive else "Albert: Escuchando durante 7 segundos...")
    heard=listener()
    if metrics:
        emit(f"[metrics] capture_ms={heard.capture_ms} audio_ms={heard.audio_ms} "
             f"transcription_ms={heard.transcription_ms} reason={heard.capture_reason} "
             f"worker_peak_rss_bytes={heard.worker_peak_rss_bytes} "
             f"stt_profile={heard.stt_profile} stt_input_ms={heard.stt_input_ms} "
             f"preprocess_ms={heard.preprocess_ms}")
    if heard.status != "TRANSCRIBED":
        emit("Albert: No pude obtener una transcripción válida ("+heard.status+").")
        return None
    if adaptive and heard.capture_reason != "SPEECH_END":
        emit("Albert: La frase quedó incompleta.")
        return None
    if not valid_text(heard.text) or not any(c.isalnum() for c in heard.text):
        emit("Albert: No pude obtener texto válido.")
        return None
    emit("Max [reconocido]: "+heard.text)
    return heard.text


def confirmed_voice(text):
    """Only exact, unambiguous affirmative phrases may confirm a preview."""
    if isinstance(text,str) and not any(mark in text for mark in ("?","¿")) and normalize(text) in {"si","confirmo","si confirmo","confirmar"}:
        return "s"
    # Negative, uncertain, missing, or corrected speech revokes the proposal.
    return "n"


def run_session(session, listener, *, adaptive=True, metrics=False, read=input, emit=print, speaker=None, voice_confirm=False):
    """Pass completed utterances to dialogue; confirmation remains explicit."""
    if voice_confirm and not adaptive:
        raise ValueError("voice confirmation requires adaptive endpoint")
    emit("AlbertIQ POC-001-H3.3. Enter para hablar o escribí. Decí salir para terminar.")
    emit("Albert: Confirmación por voz con Enter habilitada. No hay escucha de fondo." if voice_confirm
         else "Albert: La confirmación de acciones es escrita. No hay escucha de fondo.")
    while True:
        try:
            if session.pending is not None:
                line=read("Max [Enter para confirmar por voz; o s/N o corrección]: " if voice_confirm
                          else "Max [confirmación escrita: s/N o corrección]: ")
                if not line.strip():
                    if voice_confirm:
                        heard=captured_text(listener,True,metrics,emit)
                        line=confirmed_voice(heard)
                        if line=="n" and (heard is None or normalize(heard) not in {"no","cancelar","cancela","cancelalo"}):
                            emit("Albert: Confirmación no inequívoca. Cancelo la propuesta; podés reformularla.")
                    else:
                        line="n"
            else:
                line=read("Max [Enter para hablar; o escribí]: ")
                if not line.strip():
                    line=captured_text(listener,adaptive,metrics,emit)
                    if line is None:
                        emit("Albert: El contexto no cambió.")
                        continue
            start=time.monotonic()
            turn=session.handle(line)
            if metrics:
                emit(f"[metrics] dialogue_ms={round((time.monotonic()-start)*1000)} turn={turn.kind}")
            label="Albert [agente]" if turn.kind=="AGENT_RESULT" else "Albert [conversación]" if turn.kind in ("CHAT","CLARIFY") else "Albert"
            emit(label+": "+turn.message)
            # Capture has completed. Synchronous playback finishes before the
            # next input prompt; this path never starts audio capture itself.
            if speaker is not None:
                speech_start=time.monotonic()
                try:
                    spoken=speaker(spoken_message(turn,voice_confirm)) is True
                except (OSError,ValueError,RuntimeError,TypeError):
                    spoken=False
                if metrics:
                    emit(f"[metrics] speech_ms={round((time.monotonic()-speech_start)*1000)} speech_status={'COMPLETED' if spoken else 'FAILED'}")
                if not spoken:
                    speaker=None
                    emit("Albert [voz]: No pude completar la salida de voz. Continúo por texto.")
            if turn.kind=="EXIT":
                return 0
        except (EOFError,KeyboardInterrupt):
            emit("Albert: Hasta luego.")
            return 0


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device",type=int,default=None,help="Native Windows microphone index")
    parser.add_argument("--fixed",action="store_true",help="Diagnostic seven-second fixed capture")
    parser.add_argument("--metrics",action="store_true")
    parser.add_argument("--speak",action="store_true",help="Enable local Piper speech output")
    parser.add_argument("--stt-trim",action="store_true",help="Use the H4.6-B 600/1100 ms trim candidate with written confirmation")
    parser.add_argument("--voice-confirm",action="store_true",help="Enable explicit push-to-talk yes/no confirmation")
    args=parser.parse_args(argv)
    if args.device is not None and not 0<=args.device<=255:
        parser.error("device must be between 0 and 255")
    if args.voice_confirm and args.fixed:
        parser.error("--voice-confirm requires adaptive endpoint")
    if args.stt_trim and args.voice_confirm:
        parser.error("--stt-trim requires written confirmation")
    if args.stt_trim:
        print("Albert: Perfil experimental STT trim_600_1100 activo.",flush=True)
    print("Albert: Cargando Parakeet local...",flush=True)
    with Resident() as resident:
        if not resident.ready:
            print("Albert: No pude iniciar Parakeet residente. No ejecuté ninguna acción.",flush=True)
            return 2
        if args.metrics:
            print(f"[metrics] stt_model_load_ms={resident.startup_ms}",flush=True)
        speaker=None
        if args.speak:
            from piper_agent import speak
            speaker=speak
        return run_session(Conversation(),
            lambda: listen("windows",args.device,False,not args.fixed,resident,trim_audio=True) if args.stt_trim
                    else listen("windows",args.device,False,not args.fixed,resident),
            adaptive=not args.fixed,metrics=args.metrics,speaker=speaker,voice_confirm=args.voice_confirm,
            emit=lambda line: print(line,flush=True))


if __name__=="__main__":
    sys.exit(main())
