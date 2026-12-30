# POC-001-D-R1 — Native Windows loopback transport

## Target discovery

Owner reported the native Windows Ollama API reachable through PowerShell
at 127.0.0.1:11434, with qwen3:8b (8.2B, Q4_K_M, 5.2 GB model file)
installed. The WSL loopback connection was refused even after native
Ollama started. This is a transport boundary observation, not an inference
failure or proof of resource fit.

## Corrective action

Keep the original loopback request for WSL-native Ollama. Only if its
initial TCP connection is refused, before submitting a POST, use the fixed
native Windows executable /mnt/c/Windows/System32/curl.exe to request
http://127.0.0.1:11434/api/chat in the Windows network namespace.
Pass the exact same JSON through stdin, not the command line. Disable curl
configuration loading and proxy use. Do not follow redirects. No binding
changes, firewall changes, credentials, arbitrary network endpoints,
model downloads, or duplicate POST retries on provider errors. Retain
the existing response validation and authorization checks.

Native curl has a 5-second connect timeout, 45-second transfer max time
and 50-second subprocess timeout. The max-filesize argument and post-read
64 KiB cap limit accepted responses; behavior of the installed native curl
version for unknown-length responses is not yet verified. A subprocess
timeout does not prove server-side inference cancellation. No change to
model resource limits or to EXP-002 formal gates.

## Tests

Eight new offline tests verify fixed executable/URL/options, stdin body,
fallback before POST, no fallback after POST or HTTP error, native failure,
oversize, and timeout. 73 total development tests passed.
Installer accepts exact Phase C or Phase D source baselines with backup
and hash checks. Native transport and real Qwen inference remain pending
target validation.

## Target acceptance

```bash
/mnt/c/Windows/System32/curl.exe --disable --noproxy '*' --max-time 5 http://127.0.0.1:11434/api/tags
python3 -B -m unittest -q
python3 -B albert.py --llm "Albert, las princesitas del panal en YouTube"
```

Target success requires model interpretation, deterministic authorization,
and owner-observed public search results. No claim that video is playing.
