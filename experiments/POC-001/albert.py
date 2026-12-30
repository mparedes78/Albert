"""AlbertIQ Cognitive Assistant POC 0.1: text-first, explicit agent routing."""
import argparse
from dataclasses import dataclass
from enum import Enum
import re
import sys
import time
import unicodedata


class Intent(Enum):
    HARDWARE = "hardware.status"
    EXCHANGE_RATE = "research.exchange-rate"
    MEDIA = "media.playlist"
    PUBLIC_MUSIC = "media.public-music"
    MEDIA_SEARCH = "media.search"
    MEDIA_OPEN_YOUTUBE = "media.open-youtube"
    UNRECOGNIZED = "unrecognized"


@dataclass(frozen=True)
class Result:
    status: str
    message: str


def normalize(text):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", "".join(
        char for char in unicodedata.normalize("NFKD", text.casefold())
        if not unicodedata.combining(char))).split())


def activation_prefix(words):
    """Return the length of an explicit leading address to Albert, else zero."""
    prefixes=(("buenos","dias","albert"),("buen","dia","albert"),
              ("buenas","tardes","albert"),("buenas","noches","albert"),
              ("hola","albert"),("che","albert"),("buenas","albert"),("albert",))
    for prefix in prefixes:
        if tuple(words[:len(prefix)])==prefix:
            return len(prefix)
    return 0


def interpret(text):
    """A deliberately small baseline; not a language-model intent engine."""
    if not isinstance(text,str) or len(text)>512:
        return Intent.UNRECOGNIZED
    words=normalize(text).split()
    words=words[activation_prefix(words):]
    tokens=set(words)
    if " ".join(words) in {"abri youtube","abri el youtube","abre youtube","abre el youtube","abrir youtube"}:
        return Intent.MEDIA_OPEN_YOUTUBE
    # Public music is a separate, explicit intent; no arbitrary search or URL.
    if " ".join(words) in {
        "pone musica", "poneme musica", "reproduci musica", "reproducir musica",
        "pone musica en youtube", "poneme musica en youtube",
        "reproduci musica en youtube", "reproducir musica en youtube",
        "pone algo de musica", "poneme algo de musica",
        "pone algo de musica en youtube", "poneme algo de musica en youtube",
    }:
        return Intent.PUBLIC_MUSIC
    hardware=bool(tokens & {"memoria","ram","vram","gpu","hardware"})
    exchange="dolar" in tokens and bool(tokens & {"cotizacion","precio","valor","cuanto","buscame","consultame","dame","decime","dime"})
    media=bool(tokens & {"reproduci","reproducir","poneme","pone"}) and bool(tokens & {"lista","playlist"})
    # Reject ambiguous multi-intent commands instead of guessing.
    if sum((hardware,exchange,media))!=1:
        return Intent.UNRECOGNIZED
    if hardware and tokens & {"decime","dime","cuanta","cuanto","consulta","consultame","estado","disponible","disponibles","mostrame","hardware"}:
        # No mutating actions, commands, model loads or writes via intent parsing.
        if tokens & {"borra","elimina","libera","mata","reinicia","ejecuta","instala","apaga","formatea","cambia","modifica","shell"}:
            return Intent.UNRECOGNIZED
        return Intent.HARDWARE
    if exchange:
        return Intent.EXCHANGE_RATE
    if media:
        return Intent.MEDIA
    return Intent.UNRECOGNIZED


class CognitiveCore:
    def __init__(self,agents=None,interpreter=None):
        self.agents=dict(agents or {})
        self.interpreter=interpreter
    def execute(self,text):
        intent=interpret(text)
        query=""
        if intent is Intent.UNRECOGNIZED and self.interpreter is not None:
            from intent_engine import Request, authorize
            import http.client
            try:
                proposal=self.interpreter(text)
                if isinstance(proposal,Request):
                    checked=authorize(text,{"intent":proposal.intent.value,"query":proposal.query})
                    intent,query=checked.intent,checked.query
            except (OSError,ValueError,RuntimeError,TypeError,KeyError,http.client.HTTPException):
                return Result("UNAVAILABLE","No pude consultar el intérprete local de Ollama. No ejecuté ninguna acción.")
        if intent is Intent.UNRECOGNIZED:
            return Result("UNRECOGNIZED","No reconocí una consulta autorizada. No ejecuté ninguna acción.")
        agent=self.agents.get(intent)
        if agent is None:
            return Result("NOT_IMPLEMENTED","Reconocí la intención, pero ese agente todavía no está conectado. No ejecuté ninguna acción.")
        try:
            result=agent(query) if intent is Intent.MEDIA_SEARCH else agent()
        except (OSError,ValueError,RuntimeError,KeyError,TypeError):
            return Result("FAILED","No pude completar la consulta. No tengo un resultado verificado.")
        if not isinstance(result,Result):
            return Result("FAILED","El agente no devolvió un resultado válido.")
        return result



def voice_auto_allowed(text, capture_reason):
    """Optional unattended dispatch only for explicit, bounded read-only intents."""
    if capture_reason not in ("SPEECH_END","VAD_SPEECH_END"):
        return False
    words=normalize(text).split()
    if not activation_prefix(words):
        return False
    if set(words) & {"no","nunca","borra","elimina","mata","reinicia","ejecuta",
                     "instala","apaga","formatea","modifica","cambia","libera",
                     "compra","compres","comprame","vende","vender","transfiere",
                     "transferi","shell","sudo","youtube","reproduci","poneme"}:
        return False
    return interpret(text) in (Intent.HARDWARE, Intent.EXCHANGE_RATE)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command",nargs="?",help="Spanish text command")
    parser.add_argument("--llm",action="store_true",help="Enable local Ollama fallback for unrecognized text")
    parser.add_argument("--speak",action="store_true",help="Enable Spanish speech output")
    parser.add_argument("--voice",choices=("windows","piper"),default="windows",help="Speech backend (with --speak)")
    parser.add_argument("--brief-voice",action="store_true",help="Speak only the final response, retain text status messages")
    parser.add_argument("--mic",action="store_true",help="Enable explicit microphone capture in interactive mode")
    parser.add_argument("--mic-backend",choices=("wsl","windows"),default="wsl",help="Microphone capture backend")
    parser.add_argument("--hands-free",action="store_true",help="Explicit opt-in to local listening until speech or idle timeout")
    parser.add_argument("--stt-resident",action="store_true",help="Keep local Parakeet model loaded for this session")
    parser.add_argument("--mic-endpoint",action="store_true",help="Experimental native energy endpoint for Parakeet")
    parser.add_argument("--stt-engine",choices=("whisper","parakeet"),default="whisper",help="Select local STT engine")
    parser.add_argument("--stt-model",choices=("base","small"),default="base",help="Local multilingual STT model")
    parser.add_argument("--stt-normalize",action="store_true",help="Optional bounded PCM gain")
    parser.add_argument("--stt-context",action="store_true",help="Experimental domain prompt; voice confirmation required")
    parser.add_argument("--mic-device",type=int,help="Native Windows input device index")
    parser.add_argument("--capture-mode",choices=("vad-fixed","energy"),default="vad-fixed",help="Voice capture mode; fixed neural VAD is default")
    parser.add_argument("--voice-auto",action="store_true",help="Auto-confirm explicit read-only voice requests")
    parser.add_argument("--metrics",action="store_true",help="Show per-stage elapsed milliseconds")
    parser.add_argument("--interactive",action="store_true",help="Interactive text session")
    args=parser.parse_args(argv)
    if bool(args.command)==args.interactive:
        parser.error("Provide a single command or --interactive")
    if args.mic and not args.interactive:
        parser.error("--mic requires --interactive")
    if args.voice_auto and not args.mic:
        parser.error("--voice-auto requires --mic")
    if args.mic_backend=="windows" and (not args.mic or args.capture_mode!="vad-fixed"):
        parser.error("Windows microphone requires --mic with fixed VAD capture")
    if args.mic_device is not None and (args.mic_backend!="windows" or not 0<=args.mic_device<=255):
        parser.error("--mic-device requires Windows backend and index 0..255")
    if args.stt_engine=="parakeet" and (not args.mic or args.capture_mode!="vad-fixed" or args.stt_context or args.stt_model!="base"):
        parser.error("Parakeet requires --mic and fixed capture; Whisper model/context options do not apply")
    if args.stt_resident and args.stt_engine!="parakeet":
        parser.error("--stt-resident requires Parakeet")
    if args.mic_endpoint and (args.stt_engine!="parakeet" or args.mic_backend!="windows"):
        parser.error("--mic-endpoint requires native Windows Parakeet")
    if args.hands_free and not (args.mic and args.stt_engine=="parakeet" and args.stt_resident and args.mic_endpoint and args.mic_backend=="windows"):
        parser.error("--hands-free requires resident Parakeet and native endpoint")
    from hardware_agent import query_hardware
    speech_enabled=args.speak
    def timed(label, fn, *values):
        start=time.monotonic()
        try:
            return fn(*values)
        finally:
            if args.metrics:
                print(f"[metrics] {label}_ms={round((time.monotonic()-start)*1000)}",flush=True)
    def announce(message,progress=False):
        nonlocal speech_enabled
        print("Albert:",message,flush=True)
        if speech_enabled and not (progress and args.brief_voice):
            if args.voice == "piper":
                from piper_agent import speak
            else:
                from speech_agent import speak
            if not timed("speech",speak,message):
                speech_enabled=False
                print("Albert [voz]: No pude completar la síntesis de voz en español. Continúo por texto.",flush=True)
    def hardware():
        announce("Consultando la memoria y la GPU...",progress=True)
        return timed("hardware",query_hardware)
    def exchange():
        from research_agent import query_exchange_rates
        announce("Consultando las cotizaciones del dólar oficial, blue y MEP...",progress=True)
        return timed("exchange_rate",query_exchange_rates)
    def music():
        from media_agent import open_music
        announce("Abriendo música pública en YouTube...",progress=True)
        return timed("media_launch",open_music)
    def search(query):
        from media_agent import search_music
        announce("Buscando contenido público en YouTube...",progress=True)
        return timed("media_search",search_music,query)
    def open_youtube():
        from media_agent import open_youtube as launch
        announce("Abriendo YouTube...",progress=True)
        return timed("media_open_youtube",launch)
    interpreter=None
    if args.llm:
        from intent_engine import infer
        def interpreter(text):
            announce("Interpretando tu pedido con Qwen local...",progress=True)
            return timed("llm",infer,text)
    core=CognitiveCore({Intent.HARDWARE:hardware,Intent.EXCHANGE_RATE:exchange,
                        Intent.PUBLIC_MUSIC:music,Intent.MEDIA_SEARCH:search,
                        Intent.MEDIA_OPEN_YOUTUBE:open_youtube},interpreter)
    def answer(text):
        result=timed("dispatch",core.execute,text)
        announce(result.message)
        return 0 if result.status in ("SUCCESS","LAUNCH_REQUEST_ACCEPTED") else 2
    if args.interactive:
        print("AlbertIQ POC 0.1. Escribí salir para terminar.")
        from contextlib import nullcontext
        if args.stt_resident:
            from parakeet_resident import Resident
            context=Resident()
            print("Albert: Cargando Parakeet local...",flush=True)
        else:
            context=nullcontext()
        with context as resident:
            if resident is not None:
                if not resident.ready:
                    print("Albert: No pude iniciar Parakeet residente. No ejecuté ninguna acción.",flush=True)
                    return 2
                if args.metrics:
                    print(f"[metrics] stt_model_load_ms={resident.startup_ms}",flush=True)
            handsfree=args.hands_free
            if handsfree:
                print("Albert: Modo manos libres local activo. El micrófono se cierra durante la confirmación y respuesta. Ctrl+C termina la sesión.",flush=True)
            while True:
                try:
                    line="" if handsfree else input("Max [Enter para hablar; o escribí]: " if args.mic else "Max: ")
                    if args.hands_free and not handsfree and normalize(line)=="activar escucha":
                        handsfree=True
                        continue
                    if args.mic and not line.strip():
                        from stt_agent import listen
                        print("Albert: Preparando micrófono..." if args.mic_endpoint else ("Albert: Escuchando durante 7 segundos..." if args.capture_mode=="vad-fixed" else "Albert: Escuchando. Hablá y hacé una pausa al terminar..."),flush=True)
                        if args.stt_engine=="parakeet":
                            from parakeet_agent import listen as listen_parakeet
                            if handsfree:
                                heard=listen_parakeet(args.mic_backend,args.mic_device,args.stt_normalize,args.mic_endpoint,resident,True)
                            elif args.mic_endpoint or args.stt_resident:
                                heard=listen_parakeet(args.mic_backend,args.mic_device,args.stt_normalize,args.mic_endpoint,resident)
                            else:
                                heard=listen_parakeet(args.mic_backend,args.mic_device,args.stt_normalize)
                        elif args.stt_model!="base" or args.stt_normalize or args.stt_context:
                            heard=listen(args.capture_mode,args.mic_backend,args.mic_device,
                                         args.stt_model,args.stt_normalize,args.stt_context)
                        elif args.mic_backend=="windows":
                            heard=listen("vad-fixed","windows",args.mic_device)
                        else:
                            heard=listen() if args.capture_mode=="vad-fixed" else listen("energy")
                        if args.metrics:
                            print(f"[metrics] capture_ms={heard.capture_ms} audio_ms={heard.audio_ms} transcription_ms={heard.transcription_ms} speech_ms={heard.speech_ms} trailing_silence_ms={heard.trailing_silence_ms} rms={heard.rms} peak={heard.peak} reason={heard.capture_reason}",flush=True)
                            if args.stt_engine=="parakeet":
                                print(f"[metrics] stt_engine=parakeet worker_peak_rss_bytes={heard.worker_peak_rss_bytes} vad=not-measured endpoint_quiet_ms={heard.endpoint_quiet_ms} resident={args.stt_resident}",flush=True)
                        if handsfree and heard.status=="IDLE_TIMEOUT":
                            handsfree=False
                            print("Albert: Micrófono pausado por inactividad. Escribí activar escucha para volver a habilitarlo.",flush=True)
                            continue
                        if handsfree and heard.status not in ("TRANSCRIBED","NO_SPEECH","INCOMPLETE_UTTERANCE"):
                            handsfree=False
                            print("Albert: Escucha pausada por error ("+heard.status+"). Escribí activar escucha para reintentar.",flush=True)
                            continue
                        if heard.status != "TRANSCRIBED":
                            print("Albert: No pude obtener una transcripción válida ("+heard.status+").",flush=True)
                            continue
                        if handsfree and not activation_prefix(normalize(heard.text).split()):
                            print("Albert: Audio sin activación, descartado.",flush=True)
                            continue
                        print("Max [reconocido]:",heard.text,flush=True)
                        if handsfree:
                            words=normalize(heard.text).split()
                            body=" ".join(words[activation_prefix(words):])
                            if body in {"pausa la escucha","desactiva el microfono","deja de escuchar","pausa escucha","silencio"}:
                                handsfree=False
                                print("Albert: Micrófono pausado. Escribí activar escucha para reanudar.",flush=True)
                                continue
                            if not body:
                                print("Albert: Decí Albert y el pedido en la misma frase.",flush=True)
                                continue
                        if args.stt_engine=="parakeet" and not activation_prefix(normalize(heard.text).split()):
                            print("Albert: No detecté que el pedido estuviera dirigido a Albert. No ejecuté ninguna acción.",flush=True)
                            continue
                        if args.stt_engine=="whisper" and args.voice_auto and not args.stt_context and voice_auto_allowed(heard.text,heard.capture_reason):
                            print("Albert: Consulta de solo lectura autorizada en modo voz automática.",flush=True)
                        else:
                            if handsfree:
                                print("Albert: Micrófono pausado para confirmación.",flush=True)
                            confirmation=input("¿Ejecutar este pedido? [s/N]: ")
                            if normalize(confirmation) not in ("s","si"):
                                print("Albert: Pedido cancelado. No ejecuté ninguna acción.",flush=True)
                                continue
                        line=heard.text
                except (EOFError,KeyboardInterrupt):
                    print();return 0
                if normalize(line) in ("salir","exit"):
                    return 0
                answer(line)
    return answer(args.command)


if __name__=="__main__":
    sys.modules.setdefault("albert",sys.modules[__name__])
    sys.exit(main())
