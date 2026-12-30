# WA-002 — Process-scoped CUDA runtime library discovery in WSL2

Date: 2026-12-20 | EXP-001 / MAXIOMEN | Status: device discovery and CUDA synthetic inference observed; formal validation pending.

**Problem:** Windows and WSL2 NVIDIA-SMI recognized the device and the WSL guest provided /dev/dxg and libcuda.so.1, but llama.cpp initially reported no devices. Original cause is not uniquely isolated.

**Workaround:** explicitly include local executable libraries, matching CUDA 12.8 runtime package and WSL driver library directory. No driver modifications were needed.

```bash
cd ~/AlbertIQ/experiments/EXP-001/artifacts/runtime/llama-b13368
LD_LIBRARY_PATH="$PWD:$PWD/../cudart-llama-b13368-bin-ubuntu-cuda-12.8-x64:/usr/lib/wsl/lib" \
./llama-cli --list-devices
```

Observed CUDA0 NVIDIA RTX 5070 Laptop GPU, 8123 MiB total, 6999 MiB free. Verify matching artifacts and hashes before formal runs.

```bash
cd ~/AlbertIQ/experiments/EXP-001/artifacts/runtime/llama-b13368
LD_LIBRARY_PATH="$PWD:$PWD/../cudart-llama-b13368-bin-ubuntu-cuda-12.8-x64:/usr/lib/wsl/lib" \
./llama-bench -m ../../Qwen3-4B-Q4_K_M.gguf -ngl 99 -p 128 -n 32 -r 1
```

Observed pp128 975.78 t/s, tg32 78.11 t/s; build 7b923e60a (13368); one repetition; no formal telemetry or text validation. The earlier CLI unsupported --no-conversation argument was an argument failure, not a CUDA failure. No assignment persists after the process exits. Full GPU/hybrid validation remains pending; see PROB-001 for context.
