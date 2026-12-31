"""Native Windows and NVIDIA read-only adapters; no inference dependency."""
from collections.abc import Callable
import csv
import ctypes
from datetime import datetime, timedelta, timezone
import io
import os
import re
import subprocess

from .contracts import Observation
from .memory import RAM_METRICS, VRAM_METRICS

# EXP-002 adapters/nvidia_adapter.py: full physical GPU UUID, not an index.
GPU_UUID = re.compile(r"GPU-[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}",
                      re.ASCII | re.IGNORECASE)
RAM_SUBJECT = "windows-local-host"
RAM_TTL = timedelta(seconds=5)
GPU_TTL = timedelta(seconds=15)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def memory_pair(total: int, available: int) -> tuple[int, int]:
    if (type(total) is not int or type(available) is not int
            or not 0 <= available <= total or total <= 0):
        raise ValueError("Invalid memory reading")
    return total, available


def read_windows_memory() -> tuple[int, int]:
    # Adapted from 007-J snapshot and EXP-002 Windows native monitor.
    if os.name != "nt":
        raise RuntimeError("Native Windows Python required")

    class MemoryStatus(ctypes.Structure):
        _fields_ = [("length", ctypes.c_uint32), ("load", ctypes.c_uint32)] + [
            (name, ctypes.c_uint64) for name in (
                "total_phys", "avail_phys", "total_page", "avail_page",
                "total_virtual", "avail_virtual", "avail_extended_virtual")]

    status = MemoryStatus()
    status.length = ctypes.sizeof(status)
    read = ctypes.WinDLL("kernel32", use_last_error=True).GlobalMemoryStatusEx
    read.argtypes = [ctypes.POINTER(MemoryStatus)]
    read.restype = ctypes.c_int
    if not read(ctypes.byref(status)):
        raise ctypes.WinError(ctypes.get_last_error())
    return memory_pair(status.total_phys, status.avail_phys)


class WindowsMemoryProvider:
    def __init__(self, read: Callable = read_windows_memory, clock: Callable = utc_now):
        self._read = read
        self._clock = clock

    def __call__(self, subject: str, metric: str) -> Observation:
        if subject != RAM_SUBJECT or metric not in RAM_METRICS:
            raise ValueError("Outside Windows memory scope")
        at = self._clock()
        total, available = memory_pair(*self._read())
        value = total if metric == "memory.visible_total_bytes" else available
        return Observation(subject, metric, value, "GlobalMemoryStatusEx",
                           at, at + RAM_TTL)


def canonical_uuid(value: str) -> str:
    if type(value) is not str or not GPU_UUID.fullmatch(value):
        raise ValueError("Invalid GPU UUID")
    return "GPU-" + value[4:].lower()


def nvidia_query(args: tuple[str, ...]) -> str:
    # Arguments originate from fixed queries and a validated configuration UUID.
    completed = subprocess.run(["nvidia-smi", *args], timeout=12, check=True,
                               capture_output=True, text=True, encoding="ascii")
    if len(completed.stdout) > 65536:
        raise ValueError("Oversized NVIDIA response")
    return completed.stdout


def discover_nvidia(query: Callable = nvidia_query) -> tuple[str, ...]:
    raw = query(("--query-gpu=uuid", "--format=csv,noheader,nounits"))
    ids = tuple(canonical_uuid(line.strip()) for line in raw.splitlines() if line.strip())
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate GPU UUID")
    return tuple(sorted(ids))


def select_gpu(ids: tuple[str, ...], requested: str | None = None) -> str | None:
    if requested is not None:
        selected = canonical_uuid(requested)
        if selected not in ids:
            raise ValueError("Requested GPU was not discovered")
        return selected
    return ids[0] if len(ids) == 1 else None


def parse_nvidia_memory(raw: str, expected_uuid: str) -> tuple[int, int]:
    rows = list(csv.reader(io.StringIO(raw), strict=True, skipinitialspace=True))
    if len(rows) != 1 or len(rows[0]) != 3:
        raise ValueError("Expected one GPU memory row")
    uuid, total, free = (item.strip() for item in rows[0])
    if canonical_uuid(uuid) != canonical_uuid(expected_uuid):
        raise ValueError("GPU identity mismatch")
    if not all(re.fullmatch(r"[0-9]+", value, re.ASCII) for value in (total, free)):
        raise ValueError("Unavailable or malformed NVIDIA memory")
    return memory_pair(int(total) * 2**20, int(free) * 2**20)


class NvidiaMemoryProvider:
    def __init__(self, uuid: str, query: Callable = nvidia_query, clock: Callable = utc_now):
        self.uuid = canonical_uuid(uuid)
        self.subject = "nvidia:" + self.uuid
        self._query = query
        self._clock = clock

    def __call__(self, subject: str, metric: str) -> Observation:
        if subject != self.subject or metric not in VRAM_METRICS:
            raise ValueError("Outside NVIDIA memory scope")
        at = self._clock()
        raw = self._query(("-i", self.uuid, "--query-gpu=uuid,memory.total,memory.free",
                           "--format=csv,noheader,nounits"))
        total, free = parse_nvidia_memory(raw, self.uuid)
        value = total if metric == "accelerator.dedicated_memory_total_bytes" else free
        return Observation(subject, metric, value, "nvidia-smi:memory",
                           at, at + GPU_TTL)
