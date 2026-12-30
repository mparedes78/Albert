"""Strict, read-only provider executable version helpers; no private paths in reports."""
import re
from pathlib import Path
import shutil


VERSION = r"[0-9]+(?:\.[0-9]+){1,5}"


def parse_nvidia_version(text):
    if not isinstance(text,str) or len(text)>4096:
        raise ValueError("nvidia-version-output-invalid")
    # Do not mistake the driver, CUDA or NVML versions for the CLI version.
    matches = re.findall(r"(?im)^\s*NVIDIA-SMI\s+version\s*:\s*("+VERSION+r")\s*$",text)
    if len(matches)!=1:
        raise ValueError("nvidia-cli-version-unresolved")
    return matches[0]


def parse_lscpu_version(text):
    if not isinstance(text,str) or len(text)>4096:
        raise ValueError("lscpu-version-output-invalid")
    match = re.fullmatch(r"lscpu from util-linux ("+VERSION+r")\s*",text.strip())
    if not match:
        raise ValueError("lscpu-version-unresolved")
    return match.group(1)


def executable(name, fallback=None):
    resolved=shutil.which(name)
    if not resolved and fallback and Path(fallback).is_file():
        resolved=fallback
    if not resolved:
        raise FileNotFoundError("provider-executable-unavailable")
    path=Path(resolved).resolve(strict=True)
    if not path.is_file():
        raise ValueError("provider-executable-not-file")
    return str(path)


def fingerprint(path):
    """In-capture file-stat continuity only; not a binary content digest."""
    p=Path(path).resolve(strict=True)
    s=p.stat()
    return (str(p),s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)


def require_same(before,path):
    if before!=fingerprint(path):
        raise ValueError("provider-executable-changed")
