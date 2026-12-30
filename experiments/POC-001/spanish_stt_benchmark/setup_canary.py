"""Install the optional Canary model without changing the existing runtime."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile

NAME = "sherpa-onnx-nemo-canary-180m-flash-en-es-de-fr-int8"
FILES = ("encoder.int8.onnx", "decoder.int8.onnx", "tokens.txt")
ROOT = Path.home() / "AlbertIQ/runtime/parakeet"
URL = f"https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/{NAME}.tar.bz2"


def install():
    target = ROOT / NAME
    if target.exists():
        if not all((target / f).is_file() and (target / f).stat().st_size for f in FILES):
            raise SystemExit("STOPPED: incomplete existing Canary directory; inspect it manually.")
        print("Canary model already present.")
        return
    ROOT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        base = Path(tmp)
        archive = base / "model.tar.bz2"
        subprocess.run(["curl", "--fail", "--location", "--proto", "=https",
                        "--max-time", "900", "--max-filesize", "536870912",
                        "--output", str(archive), URL], check=True)
        staging = base / NAME
        staging.mkdir()
        with tarfile.open(archive, "r:bz2") as tar:
            members = {}
            for m in tar:
                if m.name in {f"{NAME}/{f}" for f in FILES}:
                    if m.name in members or not m.isfile() or not 0 < m.size <= 300*1024**2:
                        raise ValueError("Unexpected model member")
                    members[m.name] = m
            for f in FILES:
                m = members[f"{NAME}/{f}"]
                with tar.extractfile(m) as src, (staging/f).open("xb") as dst:
                    shutil.copyfileobj(src, dst)
        for f in FILES:
            print(f, hashlib.file_digest((staging/f).open("rb"), "sha256").hexdigest())
        staging.rename(target)
    print("Canary installed; actual inference still requires validation.")


if __name__ == "__main__":
    os.umask(0o077)
    install()
