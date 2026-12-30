"""Bounded Linux/WSL subprocess runner; no shell and no raw error export."""
import os
import selectors
import signal
import subprocess
import time

MAX_OUTPUT = 1024 * 1024


class GuardStop(RuntimeError):
    """A collector safety guard stopped a read-only operation."""


def process_tree_rss(root):
    """Observed Linux process tree RSS, excluding Windows-native accounting."""
    pending = [root]
    visited = set()
    total = 0
    while pending:
        pid = pending.pop()
        if pid in visited:
            continue
        visited.add(pid)
        try:
            with open(f"/proc/{pid}/status", encoding="utf-8") as handle:
                for line in handle:
                    if line.startswith("VmRSS:"):
                        total += int(line.split()[1]) * 1024
                        break
            tasks = os.listdir(f"/proc/{pid}/task")
            for task in tasks:
                try:
                    with open(f"/proc/{pid}/task/{task}/children", encoding="ascii") as handle:
                        pending.extend(int(p) for p in handle.read().split())
                except FileNotFoundError:
                    pass
        except FileNotFoundError:
            pass
    return total


def bounded_command(argv, timeout=15, guard=None, output_limit=MAX_OUTPUT):
    if not 0 < timeout <= 15 or not 0 < output_limit <= MAX_OUTPUT:
        raise ValueError("invalid provider bounds")
    if guard:
        guard()
    deadline = time.monotonic() + timeout
    proc = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            start_new_session=True, env={**os.environ, "LC_ALL":"C"})
    buffers = {proc.stdout: bytearray(), proc.stderr: bytearray()}
    total = 0
    try:
        with selectors.DefaultSelector() as selector:
            for stream in buffers:
                selector.register(stream, selectors.EVENT_READ)
            while selector.get_map():
                if guard:
                    guard()
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise subprocess.TimeoutExpired(argv[0], timeout)
                for key, _ in selector.select(min(0.1, remaining)):
                    chunk = os.read(key.fileobj.fileno(), 8192)
                    if not chunk:
                        selector.unregister(key.fileobj)
                        continue
                    total += len(chunk)
                    if total > output_limit:
                        raise ValueError("provider output cap")
                    buffers[key.fileobj].extend(chunk)
        proc.wait(timeout=max(0.01, deadline-time.monotonic()))
        if proc.returncode:
            raise subprocess.CalledProcessError(proc.returncode, argv[0])
        if guard:
            guard()
        return buffers[proc.stdout].decode("utf-8-sig")
    finally:
        if proc.returncode is None:
            # Do not poll/reap the leader first: a descendant may still hold
            # the pipes after the leader exits. The unreaped leader anchors its
            # process-group identifier during cleanup.
            # Only this query's Linux process group; Windows interop termination
            # is not guaranteed to clean up remote descendants on every WSL build.
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait(timeout=2)
        proc.stdout.close()
        proc.stderr.close()
