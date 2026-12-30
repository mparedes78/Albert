# POC-001-E — Local speech output

## Objective and hypothesis

Reuse native Windows speech synthesis to add optional spoken status and
result messages without installing another model, accessing microphones or
changing the cognitive core's authorization.

## Architecture and constraints

The CLI retains text output. With --speak, the same trusted application
messages are passed as UTF-8 plaintext on stdin to a fixed, encoded
Windows PowerShell script using System.Speech.Synthesis.SpeechSynthesizer.
The encoded script is static, not influenced by user text or model output.
No SSML, scripts from input, downloads, network calls, login, voice
recognition, or recording. Select an installed enabled Spanish voice;
prefer es-AR when available, otherwise the first enabled Spanish voice.
If none is present, fail gracefully instead of silently selecting English.
Speak synchronously to the Windows default audio device. Audio mixing and
device selection remain with Windows. If synthesis fails, disable speech
for the remainder of the current CLI session and continue in text mode.
Speech completion does not prove the owner heard audio.

## Implementation and resources

One native PowerShell process per spoken message; progress and result are
spoken sequentially, so speech adds latency to action dispatch. Bound
message size to 1200 Python characters and timeout to 60 seconds per call.
No permanent speech service and no independent proof of Windows process
cleanup after timeout. No additional AI model. Actual host overhead,
installed voice inventory and audio output remain unmeasured.

## Tests and acceptance

Nine offline tests added (82 POC tests in total passed in development).
They cover text-as-data on stdin, fixed script, length bounds, no Spanish
voice, unavailable launcher, timeout, progress and result ordering,
default silent mode, graceful text fallback and refusal behavior.

Target smoke:
```bash
python3 -B -m unittest -q
python3 -B albert.py --speak "Albert, decime cuánta RAM y GPU tenemos disponible"
python3 -B albert.py --llm --speak "Albert, las princesitas del panal en YouTube"
```

Acceptance requires the owner to hear the Spanish announcement and result,
and the underlying action to work as before. No action is inferred from
speech; all input is still text. Actual native synthesis and audio
availability are pending validation. No changes to formal EXP-002 gates.
