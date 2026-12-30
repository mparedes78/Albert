"""Optional native Windows speech output for AlbertIQ; no microphone or network."""
import base64
import subprocess

POWERSHELL = "/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe"
MAX_TEXT = 1200
TIMEOUT = 60
SCRIPT = r"""
$ErrorActionPreference = 'Stop'
$synth = $null
try {
    [Console]::InputEncoding = [System.Text.Encoding]::UTF8
    $text = [Console]::In.ReadToEnd()
    if ([string]::IsNullOrWhiteSpace($text) -or $text.Length -gt 2400) { exit 2 }
    Add-Type -AssemblyName System.Speech
    $synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
    $voices = @($synth.GetInstalledVoices() | Where-Object {
        $_.Enabled -and $_.VoiceInfo.Culture.TwoLetterISOLanguageName -eq 'es'
    })
    if ($voices.Count -eq 0) { exit 3 }
    $preferred = @($voices | Where-Object { $_.VoiceInfo.Culture.Name -eq 'es-AR' })
    if ($preferred.Count -gt 0) { $selected = $preferred[0] }
    else { $selected = $voices[0] }
    $synth.SelectVoice($selected.VoiceInfo.Name)
    $synth.SetOutputToDefaultAudioDevice()
    $synth.Speak($text)
    exit 0
} catch {
    exit 1
} finally {
    if ($null -ne $synth) { $synth.Dispose() }
}
"""
ENCODED_SCRIPT = base64.b64encode(SCRIPT.encode("utf-16-le")).decode("ascii")


def speak(text):
    """Return whether the synchronous synthesis call reported completion."""
    if not isinstance(text, str) or not text.strip() or len(text) > MAX_TEXT:
        return False
    # The only dynamic value is spoken plaintext on stdin, not script or SSML.
    try:
        result = subprocess.run(
            [POWERSHELL, "-NoProfile", "-NonInteractive", "-EncodedCommand", ENCODED_SCRIPT],
            input=text.encode("utf-8"), stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, timeout=TIMEOUT, shell=False, check=False,
        )
        return result.returncode == 0
    except (OSError, UnicodeError, subprocess.TimeoutExpired):
        return False
