"""POC-001-C: request a public YouTube music video via the default Windows browser."""
import subprocess
from albert import Result

POWERSHELL = "/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe"
VIDEO_URL = "https://www.youtube.com/watch?v=CFGLoQIhmow"
VIDEO_TITLE = "Lofi Girl — lofi hip hop mix (Part 1)"
TIMEOUT_SECONDS = 8
# This constant script contains no data taken from the command or environment.
SCRIPT = (
    "try { Start-Process -FilePath '" + VIDEO_URL +
    "' -ErrorAction Stop; exit 0 } catch { exit 1 }"
)


def _launch(script):
    """Request OS URL launch; do not claim browser or playback verification."""
    try:
        completed = subprocess.run(
            [POWERSHELL, "-NoProfile", "-NonInteractive", "-Command", script],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, shell=False,
            timeout=TIMEOUT_SECONDS, check=False,
        )
    except subprocess.TimeoutExpired:
        return Result("UNVERIFIED", "La solicitud al navegador agotó el tiempo. No puedo confirmar si se abrió.")
    except OSError:
        return Result("UNAVAILABLE", "No pude acceder al lanzador de Windows. No se confirmó ninguna apertura.")
    if completed.returncode != 0:
        return Result("FAILED", "Windows no confirmó la solicitud de apertura. No puedo confirmar reproducción.")
    return Result("LAUNCH_REQUEST_ACCEPTED","Windows aceptó la solicitud.")


def open_music():
    result=_launch(SCRIPT)
    if result.status != "LAUNCH_REQUEST_ACCEPTED":
        return result
    return Result("LAUNCH_REQUEST_ACCEPTED",
                  f"Windows aceptó abrir {VIDEO_TITLE} en YouTube. "
                  "No necesito acceder a tu cuenta. No puedo confirmar todavía que el audio esté reproduciéndose.")



def search_music(query):
    """Open a public YouTube results page; never send a model-generated URL."""
    from urllib.parse import quote
    from intent_engine import safe_query
    if not safe_query(query):
        return Result("UNRECOGNIZED","Búsqueda no autorizada.")
    url="https://www.youtube.com/results?search_query="+quote(query,safe="")
    script="try { Start-Process -FilePath '"+url+"' -ErrorAction Stop; exit 0 } catch { exit 1 }"
    result=_launch(script)
    if result.status != "LAUNCH_REQUEST_ACCEPTED":
        return result
    return Result("LAUNCH_REQUEST_ACCEPTED","Windows aceptó abrir los resultados públicos de YouTube. "
                  "Todavía no seleccioné un video ni confirmé reproducción.")


def open_youtube():
    """Open the fixed public homepage, not a claimed media playback."""
    script="try { Start-Process -FilePath 'https://www.youtube.com/' -ErrorAction Stop; exit 0 } catch { exit 1 }"
    result=_launch(script)
    if result.status!="LAUNCH_REQUEST_ACCEPTED":
        return result
    return Result("LAUNCH_REQUEST_ACCEPTED","Windows aceptó abrir YouTube. No inicié reproducción.")
