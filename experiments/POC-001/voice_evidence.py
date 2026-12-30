"""Bounded voice metrics; optional dry-run-only capture and review diagnostics."""
from collections import Counter
from datetime import datetime,timezone
import json
import os
from pathlib import Path

from albert import Result
from review_protocol import VERSION as REVIEW_VERSION

MAX_ROWS=256
TIMING_FIELDS=("tts_synthesis_ms","wav_duration_ms","playback_wall_ms",
               "native_prepare_ms","native_play_sync_ms",
               "post_capture_to_playback_invocation_ms","post_capture_to_play_sync_call_upper_proxy_ms")
CAPTURE_STATUSES={"TRANSCRIBED","CAPTURE_FAILED","NO_SPEECH","IDLE_TIMEOUT",
                  "INCOMPLETE_UTTERANCE","MODEL_UNAVAILABLE","TRANSCRIPTION_FAILED"}
TURN_KINDS={"CHAT","CLARIFY","CONFIRM","AGENT_RESULT","CANCELLED","EXPIRED",
            "INVALID","REJECTED","UNAVAILABLE","RESET","EXIT","NO_PENDING","NO_RETRY","CONFIRM_RETRY"}


REVIEW_DECISIONS={"ACCEPTED","CANCELLED","CORRECTION","NO_SPEECH_RETRY","AMBIGUOUS_RETRY",
                  "AMBIGUOUS_REVOKED","RETRY_EXHAUSTED","EXPIRED","CAPTURE_FAILED",
                  "INVALID_CAPTURE","PLAYBACK_FAILED","STOP"}

def number(value):
    return value if type(value) is int and 0<=value<2**63 else None


class VoiceEvidence:
    def __init__(self,dry_run,review_debug=False):
        if review_debug and not dry_run:
            raise ValueError("review diagnostics require dry-run")
        self.dry_run=dry_run
        self.review_debug=review_debug
        self.review_rows=[]
        self.capture_rows=[]
        self.rows=[]
        self.session_end="NORMAL"
        self.turn_counts=Counter()
        self.capture_counts=Counter()
        self.review_counts=Counter()
        self.dispatch_attempts=0
        self.dispatch_failures=0
        self.dispatch_statuses=Counter()

    def capture(self,heard,context=None):
        status=heard.status if heard.status in CAPTURE_STATUSES else "OTHER"
        self.capture_counts[status]+=1
        if not self.review_debug or len(self.capture_rows)>=MAX_ROWS:
            return None
        row={"sequence":sum(self.capture_counts.values()),
             "context":context if context in {"IDLE","FOLLOWUP","REVIEW"} else None,
             "status":status,
             "reason":heard.capture_reason[:128] if isinstance(heard.capture_reason,str) else None,
             "transcript":heard.text[:512] if isinstance(heard.text,str) else None,
             "capture_ms":number(heard.capture_ms),
             "audio_ms":number(heard.audio_ms),
             "transcription_ms":number(heard.transcription_ms),
             "route":None}
        self.capture_rows.append(row)
        return row

    def review(self,decision,heard=None,preview=None):
        decision=decision if decision in REVIEW_DECISIONS else "OTHER"
        self.review_counts[decision]+=1
        if self.review_debug and len(self.review_rows)<MAX_ROWS:
            def bounded(text,limit):
                return text[:limit] if isinstance(text,str) else None
            self.review_rows.append({
                "decision":decision,
                "status":(heard.status if heard.status in CAPTURE_STATUSES else "OTHER") if heard else "NO_CAPTURE",
                "reason":bounded(heard.capture_reason,128) if heard else None,
                "transcript":bounded(heard.text,512) if heard else None,
                "preview":bounded(preview,1024),
            })

    def turn(self,kind,heard,dialogue_ms,speech_ms,speech_status,post_capture_ms,turn_wall_ms=None,timings=None):
        kind=kind if kind in TURN_KINDS else "OTHER"
        self.turn_counts[kind]+=1
        if len(self.rows)>=MAX_ROWS:
            return
        timings=timings or {}
        self.rows.append({"turn":kind,"capture_status":(heard.status if heard.status in CAPTURE_STATUSES else "OTHER") if heard else None,"capture_ms":number(heard.capture_ms) if heard else None,
                          "audio_ms":number(heard.audio_ms) if heard else None,
                          "transcription_ms":number(heard.transcription_ms) if heard else None,
                          "worker_peak_rss_bytes":number(heard.worker_peak_rss_bytes) if heard else None,
                          "dialogue_ms":number(dialogue_ms),"speech_ms":number(speech_ms),
                          "speech_status":speech_status if speech_status in {"COMPLETED","FAILED","NOT_REQUESTED","UNAVAILABLE","INTERRUPTED"} else "OTHER",
                          "post_capture_ms":number(post_capture_ms),"turn_wall_ms":number(turn_wall_ms),
                          "endpoint_quiet_ms":number(heard.endpoint_quiet_ms) if heard and heard.capture_reason=="SPEECH_END" else None,
                          "capture_return_to_transcript_ms":number(heard.capture_return_to_transcript_ms) if heard else None,
                          **{field:number(timings.get(field)) for field in TIMING_FIELDS},
                          "time_to_first_audio_ms":None})

    def execute(self,plan,real_executor):
        self.dispatch_attempts+=1
        if self.dry_run:
            self.dispatch_statuses["FIXTURE"]+=1
            return Result("FIXTURE","Simulación: pedido confirmado. No ejecuté ningún agente real.")
        try:
            result=real_executor(plan)
            status=result.status if isinstance(result,Result) and result.status in {"SUCCESS","PARTIAL","LAUNCH_REQUEST_ACCEPTED","FAILED","UNAVAILABLE","UNVERIFIED","UNRECOGNIZED","NOT_IMPLEMENTED"} else "OTHER"
            self.dispatch_statuses[status]+=1
            if status not in {"SUCCESS","PARTIAL","LAUNCH_REQUEST_ACCEPTED"}:
                self.dispatch_failures+=1
            return result
        except (KeyboardInterrupt,EOFError):
            self.dispatch_statuses["INTERRUPTED"]+=1
            raise
        except Exception:
            self.dispatch_statuses["EXCEPTION"]+=1
            self.dispatch_failures+=1
            raise

    def save(self,exit_code):
        root=Path.home()/"AlbertIQ"/"evidence"/"POC-001"/"voice-interaction"
        root.mkdir(parents=True,exist_ok=True,mode=0o700)
        report={"kind":"POC-001-H4.6-A-R1-voice-session-not-formal-experiment",
                "review_protocol_version":REVIEW_VERSION,"session_end":("ERROR" if exit_code else self.session_end),
                "timing_schema_version":2,"acoustic_onset":"NOT_MEASURED",
                "dry_run":self.dry_run,"exit_code":exit_code,
                "capture_counts":dict(self.capture_counts),"turn_counts":dict(self.turn_counts),
                "review_counts":dict(self.review_counts),
                "dispatch_attempts":self.dispatch_attempts,"dispatch_failures":self.dispatch_failures,
                "dispatch_statuses":dict(self.dispatch_statuses),
                "rows_truncated":sum(self.turn_counts.values())>len(self.rows),
                "rows":self.rows,"manual_audibility_and_action_review":"PENDING"}
        if self.review_debug:
            report["capture_debug"]={"contains_capture_text":True,"records":self.capture_rows,
                                     "truncated":sum(self.capture_counts.values())>len(self.capture_rows)}
            report["review_debug"]={"contains_review_text":True,"records":self.review_rows,
                                    "truncated":sum(self.review_counts.values())>len(self.review_rows)}
        path=root/("h46ar1-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")+".json")
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"w",encoding="utf-8") as out:
            json.dump(report,out,indent=2)
        return path
