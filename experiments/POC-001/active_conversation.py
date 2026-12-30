"""H4.5 foreground voice dialogue with revision-bound confirmation."""
import argparse
import math
import re
import sys
import time

from albert import activation_prefix, normalize
from conversation_core import Conversation, Turn, valid_text, dispatch, plan_preview
from voice_evidence import VoiceEvidence
from intent_contracts import explicit_domain
from parakeet_agent import listen
from parakeet_resident import Resident
from piper_agent import SpeechTiming
from voice_conversation import spoken_message
from voice_format import clean_for_speech
from review_protocol import addressed_approval, RETRY_FRAGMENTS

FOLLOWUP_SECONDS=30
CONFIRM_SECONDS=20
MAX_CONFIRM_RETRIES=1
TRANSIENT_ERRORS={"native-capture-overflow","native-capture-read-portaudio",
                  "native-capture-short-frame","native-startup-unstable",
                  "native-capture-read-oserror"}
CANCEL={"no","cancelar","cancela","cancelalo","cancela todo","olvidalo"}
REVIEW_CANCEL=CANCEL|{"para","basta","negativo","rechazo","stop","cancel"}
STOP={"deja de escuchar","pausa la escucha","desactiva el microfono","salir","terminar sesion"}


def addressed(text):
    """Return original-cased remainder after an exact existing wake prefix."""
    if not valid_text(text):
        return None
    words=normalize(text).split()
    n=activation_prefix(words)
    if not n:
        return None
    # Remove only the leading address; retain the literal request and its case.
    matches=list(re.finditer(r"[^\W_]+",text,re.UNICODE))
    if len(matches)<n:
        return None
    end=matches[n-1].end()
    body=text[end:].lstrip(" ,.!?¿¡:;-")
    # Fail closed if punctuation/tokenization made the prefix ambiguous.
    if normalize(body).split()!=words[n:]:
        return None
    return body


def addressed_confirmation(text,body):
    return body is not None and addressed_approval(text)


def review_input(text,body):
    """Route only narrow, explicit review utterances; never infer consent."""
    if normalize(text) in REVIEW_CANCEL or (body is not None and normalize(body) in REVIEW_CANCEL):
        return "n"
    if addressed_confirmation(text,body):
        return "s"
    if (body is not None and not any(mark in text for mark in ("?","¿"))
            and body.lower().startswith(("mejor ","no, mejor "))):
        # The core invalidates the previous revision and validates the new
        # one. A correction can never also confirm.
        if body.lower().startswith("no, mejor "):
            return "Mejor "+body[10:].strip() if not explicit_domain(body[10:]) else body
        return body
    return None


def review_retry_candidate(text,body):
    """A short undecidable fragment may request clarification, never consent."""
    residual=(body if body is not None else text).strip(" ,.!?¿¡:;…")
    fragment=normalize(residual)
    if not residual or fragment in RETRY_FRAGMENTS:
        return True
    # Unicode letters, not a vocabulary of observed ASR mistakes. Limit a
    # generic retry to a single word; do not retain a conflicting new request.
    return bool(re.fullmatch(r"[^\W\d_]{1,24}",residual,re.UNICODE))


def run_active(session, listener, *, speaker=None, metrics=False, emit=print, clock=time.monotonic, evidence=None, review_debug=False):
    """One foreground loop; no capture while interpreting or playing replies."""
    emit("AlbertIQ POC-001-H4.6-A-R1. Escucha activa local. Decí Albert y tu pedido.")
    emit("Albert: Para confirmar decí Albert, sí; para cancelar, Albert, no; para corregir, Albert, mejor seguido del cambio. Para cerrar la escucha: Albert, deja de escuchar.")
    followup_until=0
    confirm_until=0
    consecutive_errors=0
    confirm_retries=0
    speech_required=speaker is not None

    def review_trace(heard, decision):
        # Raw text is opt-in and restricted to dry-run review diagnostics.
        if evidence is not None:
            evidence.review(decision,heard,plan_preview(session.pending) if session.pending is not None else None)
        if review_debug:
            emit("[review-debug] status="+str(heard.status if heard else "NO_CAPTURE")+
                 " reason="+repr(heard.capture_reason if heard else None)+
                 " transcript="+repr(heard.text if heard else None)+
                 " decision="+decision)

    def review_reply(kind,message,heard=None,captured_at=None,listen_start=None):
        start=clock() if captured_at is None else captured_at
        announcement_started=clock()
        try:
            speech_ms,status,timing=announce(Turn(kind,message),captured_at)
        except (KeyboardInterrupt,EOFError):
            if evidence is not None:
                evidence.turn(kind,heard,0,round((clock()-announcement_started)*1000),"INTERRUPTED",
                    round((clock()-start)*1000),round((clock()-listen_start)*1000) if listen_start is not None else None)
            raise
        post_ms=round((clock()-start)*1000)
        total_ms=round((clock()-listen_start)*1000) if listen_start is not None else None
        if evidence is not None:
            evidence.turn(kind,heard,0,speech_ms,status,post_ms,total_ms,timings=timing)
        return status

    def revoke(reason,heard=None,captured_at=None,listen_start=None):
        nonlocal followup_until,confirm_until,confirm_retries
        session.discard_request()
        followup_until=confirm_until=confirm_retries=0
        review_reply("CANCELLED",reason+" No ejecuté ninguna acción.",heard,captured_at,listen_start)

    def retry_review(heard,decision,captured_at,listen_start):
        nonlocal confirm_retries
        # Never renew the offer or its original deadlines.
        if clock()>=confirm_until or confirm_retries>=MAX_CONFIRM_RETRIES:
            review_trace(heard,"RETRY_EXHAUSTED" if clock()<confirm_until else "EXPIRED")
            revoke("No hubo una confirmación válida.",heard,captured_at,listen_start)
            return
        confirm_retries+=1
        review_trace(heard,decision)
        status=review_reply("CONFIRM_RETRY",
            "No ejecuté ninguna acción. Sigue pendiente: "+plan_preview(session.pending).rstrip(".")+". Decí Albert, sí o Albert, no.",
            heard,captured_at,listen_start)
        if speech_required and status!="COMPLETED":
            review_trace(None,"PLAYBACK_FAILED")
            revoke("No pude reproducir el pedido de confirmación.")

    def announce(turn,captured_at=None):
        nonlocal speaker
        emit("Albert: "+turn.message)
        if speaker is None:
            return 0,("UNAVAILABLE" if speech_required else "NOT_REQUESTED"),{}
        start=clock()
        # Active confirmation requires a fresh explicit address.
        if turn.kind=="CONFIRM" and session.pending is not None:
            # Reuse the deterministic plan preview; never speak terminal syntax.
            message=clean_for_speech(plan_preview(session.pending).rstrip(".")+
                                     ". Decí Albert, sí o Albert, no.")
        else:
            message=spoken_message(turn,True)
        timing={}
        speaker_started=clock()
        try:
            spoken=speaker(message)
            ok=spoken.ok if isinstance(spoken,SpeechTiming) else spoken is True
            if isinstance(spoken,SpeechTiming):
                for field in ("tts_synthesis_ms","wav_duration_ms","playback_wall_ms","native_prepare_ms","native_play_sync_ms"):
                    timing[field]=getattr(spoken,field)
                if captured_at is not None and spoken.playback_invocation_offset_ms is not None:
                    timing["post_capture_to_playback_invocation_ms"]=round((speaker_started-captured_at)*1000)+spoken.playback_invocation_offset_ms
        except (ValueError,TypeError,OSError,RuntimeError):
            ok=False
        elapsed=round((clock()-start)*1000)
        status="COMPLETED" if ok else "FAILED"
        if metrics:
            emit(f"[metrics] speech_ms={elapsed} speech_status={status}")
        if not ok:
            speaker=None
            emit("Albert [voz]: Continúo por texto; las propuestas no podrán confirmarse por voz.")
        return elapsed,status,timing

    try:
        while True:
            now=clock()
            if session.pending is not None and now>=confirm_until:
                review_trace(None,"EXPIRED")
                revoke("La confirmación caducó.")
            if session.pending is None and followup_until and now>=followup_until:
                session.discard_request()
                followup_until=0
            pending=session.pending is not None
            active=not pending and bool(followup_until)
            deadline=confirm_until if pending else followup_until if active else now+60
            idle=max(1,min(60,math.ceil(deadline-now)))
            def ready(discarded):
                emit("Albert: Escuchando confirmación. Decí Albert, sí o Albert, no." if pending else
                     "Albert: Escuchando tu respuesta." if active else "Albert: A la escucha. Decí Albert.")
                if metrics:
                    emit(f"[mic] startup_discarded_blocks={discarded}")
            listen_start=clock()
            heard=listener(idle,ready)
            captured_at=clock()
            context="REVIEW" if pending else "FOLLOWUP" if active else "IDLE"
            debug_row=evidence.capture(heard,context) if evidence is not None else None
            if review_debug:
                # Emit before recipient, intention, validity or review filters.
                # repr escapes control characters; no transcript changes routing.
                emit("[stt-debug] context="+context+" status="+str(heard.status)+
                     " reason="+repr(heard.capture_reason)+" transcript="+repr(heard.text))
            def capture_route(route):
                if debug_row is not None:
                    debug_row["route"]=route
                if review_debug:
                    emit("[stt-debug] route="+route)
            if metrics:
                emit(f"[metrics] capture_ms={heard.capture_ms} audio_ms={heard.audio_ms} transcription_ms={heard.transcription_ms} reason={heard.capture_reason} worker_peak_rss_bytes={heard.worker_peak_rss_bytes}")
            now=clock()
            if heard.status=="CAPTURE_FAILED":
                capture_route("CAPTURE_FAILED")
                if pending:
                    review_trace(heard,"CAPTURE_FAILED")
                    revoke("Falló la captura de confirmación.",heard,captured_at,listen_start)
                consecutive_errors+=1
                if consecutive_errors==1 and heard.capture_reason in TRANSIENT_ERRORS:
                    emit("Albert: Fallo transitorio del micrófono. Rearmando una vez.")
                    # No action is retried; only a fresh listening window.
                    continue
                emit("Albert: Escucha detenida por error de captura. Reiniciá cuando el micrófono esté disponible.")
                session.discard_request()
                return 2
            consecutive_errors=0
            if heard.status=="IDLE_TIMEOUT":
                capture_route("IDLE_TIMEOUT")
                if pending:
                    review_trace(heard,"EXPIRED")
                    revoke("La confirmación caducó.",heard,captured_at,listen_start)
                elif active:
                    session.discard_request()
                    followup_until=0
                    emit("Albert: Volví a la espera de mi nombre.")
                continue
            if heard.status!="TRANSCRIBED" or heard.capture_reason!="SPEECH_END" or not valid_text(heard.text) or not any(c.isalnum() for c in heard.text):
                capture_route("INVALID_OR_MISSING_TRANSCRIPT")
                if pending:
                    if heard.status=="NO_SPEECH" and heard.capture_reason=="SPEECH_END":
                        retry_review(heard,"NO_SPEECH_RETRY",captured_at,listen_start)
                    else:
                        review_trace(heard,"INVALID_CAPTURE")
                        revoke("No hubo una confirmación válida.",heard,captured_at,listen_start)
                continue
            body=addressed(heard.text)
            if body is not None and normalize(body) in STOP:
                capture_route("STOP")
                if pending:
                    review_trace(heard,"STOP")
                session.discard_request()
                emit("Albert: Escucha cerrada.")
                return 0
            if pending:
                # A bare negative may cancel, but no ambient affirmative is
                # allowed to authorize a pending public/read-only action.
                if now>=confirm_until:
                    capture_route("REVIEW_EXPIRED")
                    review_trace(heard,"EXPIRED")
                    revoke("La confirmación caducó.",heard,captured_at,listen_start)
                    continue
                line=review_input(heard.text,body)
                if line is None:
                    # No new utterance can authorize via the retry branch.
                    if review_retry_candidate(heard.text,body):
                        capture_route("REVIEW_RETRY_CANDIDATE")
                        retry_review(heard,"AMBIGUOUS_RETRY",captured_at,listen_start)
                    else:
                        capture_route("REVIEW_REVOKED")
                        review_trace(heard,"AMBIGUOUS_REVOKED")
                        revoke("Confirmación no inequívoca o no dirigida a Albert.",heard,captured_at,listen_start)
                    continue
                capture_route("REVIEW_TO_CORE")
                review_trace(heard,"ACCEPTED" if line=="s" else "CANCELLED" if line=="n" else "CORRECTION")
            else:
                if active and now>=followup_until:
                    session.discard_request()
                    followup_until=0
                    active=False
                if body is None and not active:
                    # Only opt-in debug displays/saves ambient speech. It is
                    # never forwarded to the dialogue model or history.
                    capture_route("IGNORED_NOT_ADDRESSED")
                    continue
                if body is not None and not body:
                    line="Hola Albert"
                else:
                    line=body if body is not None else heard.text
                if addressed_confirmation(heard.text,body):
                    line="s"
                elif active and normalize(line) in CANCEL:
                    line="cancelar"
                # A new addressed request starts a fresh chain only when the
                # follow-up window has expired. The dialogue history persists.
                capture_route("DIALOGUE_TO_CORE")
            emit("Max [reconocido]: "+heard.text)
            start=clock()
            turn=session.handle(line)
            dialogue_ms=round((clock()-start)*1000)
            if metrics:
                emit(f"[metrics] dialogue_ms={dialogue_ms} turn={turn.kind}")
            announcement_started=clock()
            try:
                speech_ms,speech_status,timing=announce(turn,captured_at)
            except (KeyboardInterrupt,EOFError):
                if evidence is not None:
                    evidence.turn(turn.kind,heard,dialogue_ms,
                        round((clock()-announcement_started)*1000),"INTERRUPTED",
                        round((clock()-captured_at)*1000),round((clock()-listen_start)*1000))
                raise
            post_ms=round((clock()-captured_at)*1000)
            total_ms=round((clock()-listen_start)*1000)
            # This proxy removes the native synchronous call duration, but
            # still includes process handoff and cleanup. It is not acoustic onset.
            invocation=timing.get("post_capture_to_playback_invocation_ms")
            sync=timing.get("native_play_sync_ms")
            if speech_status=="COMPLETED" and invocation is not None and sync is not None and post_ms-sync>=invocation:
                timing["post_capture_to_play_sync_call_upper_proxy_ms"]=post_ms-sync
            if metrics:
                if timing:
                    emit("[metrics] "+" ".join(f"{k}={v}" for k,v in timing.items())+" time_to_first_audio_ms=not-measured")
                emit(f"[metrics] endpoint_quiet_ms={heard.endpoint_quiet_ms} capture_return_to_transcript_ms={heard.capture_return_to_transcript_ms}")
                emit(f"[metrics] post_capture_ms={post_ms} turn_wall_ms={total_ms}")
            if evidence is not None:
                evidence.turn(turn.kind,heard,dialogue_ms,speech_ms,speech_status,post_ms,total_ms,timings=timing)
            if turn.kind=="EXIT":
                return 0
            if turn.kind=="CONFIRM":
                if speech_required and speech_status!="COMPLETED":
                    review_trace(None,"PLAYBACK_FAILED")
                    revoke("No pude reproducir la propuesta.")
                    continue
                followup_until=0
                confirm_until=min(session.deadline,clock()+CONFIRM_SECONDS)
                confirm_retries=0
            elif turn.kind in {"CHAT","CLARIFY","UNAVAILABLE","REJECTED"}:
                confirm_until=0
                followup_until=clock()+FOLLOWUP_SECONDS
            else:
                confirm_until=followup_until=0
    except (KeyboardInterrupt,EOFError):
        if evidence is not None:
            evidence.session_end="INTERRUPTED"
        session.discard_request()
        emit("Albert: Escucha cerrada.")
        return 0


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--device",type=int)
    p.add_argument("--speak",action="store_true")
    p.add_argument("--metrics",action="store_true")
    p.add_argument("--dry-run",action="store_true",help="Simulate all agent actions")
    p.add_argument("--report",action="store_true",help="Save bounded metrics; with --review-debug include all capture text and review previews")
    p.add_argument("--review-debug",action="store_true",help="Display every capture and confirmation diagnostic (including ambient text); save with --report, dry-run only")
    args=p.parse_args(argv)
    if args.review_debug and not args.dry_run:
        p.error("--review-debug requires --dry-run")
    if args.device is not None and not 0<=args.device<=255:
        p.error("device must be between 0 and 255")
    print("Albert: Cargando Parakeet local...",flush=True)
    with Resident() as resident:
        if not resident.ready:
            print("Albert: No pude iniciar Parakeet. No ejecuté ninguna acción.",flush=True)
            return 2
        if args.metrics:
            print(f"[metrics] stt_model_load_ms={resident.startup_ms}",flush=True)
        speaker=None
        if args.speak:
            from piper_agent import speak_profiled
            speaker=speak_profiled
        evidence=VoiceEvidence(args.dry_run,review_debug=args.review_debug)
        if args.dry_run:
            print("Albert: Simulación activa. No se ejecutarán agentes reales.",flush=True)
        result=run_active(Conversation(executor=lambda plan:evidence.execute(plan,dispatch)),
            lambda idle,ready: listen("windows",args.device,False,True,resident,True,on_ready=ready,idle_seconds=idle),
            speaker=speaker,metrics=args.metrics,emit=lambda line: print(line,flush=True),
            evidence=evidence if args.report else None,review_debug=args.review_debug)
        if args.report:
            print("REPORT:",evidence.save(result),flush=True)
        return result


if __name__=="__main__":
    sys.exit(main())
