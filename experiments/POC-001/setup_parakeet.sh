#!/usr/bin/env bash
# Explicit optional dependency installation. No system packages or microphone capture.
set -euo pipefail
umask 077
root="$HOME/AlbertIQ/runtime/parakeet"
name=sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8
mkdir -p "$root"
python3 -m venv "$root/venv"
"$root/venv/bin/python" -m pip install --only-binary=:all: sherpa-onnx numpy
"$root/venv/bin/python" -m pip freeze > "$root/installed-versions.txt"
files=(encoder.int8.onnx decoder.int8.onnx joiner.int8.onnx tokens.txt)
if [[ ! -d "$root/$name" ]]; then
    tmp="$(mktemp -d "$root/download.XXXXXXXX")"
    trap 'rm -rf -- "$tmp"' EXIT
    curl --fail --location --proto '=https' --max-time 900 --output "$tmp/model.tar.bz2" "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/$name.tar.bz2"
    members=()
    for f in "${files[@]}"; do members+=("$name/$f"); done
    python3 -c 'import bz2, shutil, sys; shutil.copyfileobj(bz2.open(sys.argv[1], "rb"), sys.stdout.buffer)' "$tmp/model.tar.bz2" | tar -xf - -C "$tmp" --no-same-owner --no-same-permissions "${members[@]}"
    for f in "${files[@]}"; do [[ -s "$tmp/$name/$f" && ! -L "$tmp/$name/$f" ]]; done
    mv "$tmp/$name" "$root/$name"
    (cd "$tmp" && sha256sum model.tar.bz2) > "$root/download-sha256.txt"
fi
for f in "${files[@]}"; do [[ -s "$root/$name/$f" && ! -L "$root/$name/$f" ]]; done
(cd "$root/$name" && sha256sum "${files[@]}") > "$root/model-sha256.txt"
"$root/venv/bin/python" -c 'import sherpa_onnx,numpy; print("Parakeet runtime imports: PASS")'
echo "Setup complete; actual model inference remains to be tested."
