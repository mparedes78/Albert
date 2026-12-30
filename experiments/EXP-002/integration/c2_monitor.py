"""Bounded C2.1 diagnostic logic; independent of Windows API and formal gates."""
import time

MIB = 2**20
GIB = 2**30
MIN_HOST_RAM = 4096*MIB
MIN_DISK = 10*GIB
MAX_RSS = 128*MIB
MAX_GAP = 1.0
TARGET_GAP = 0.25
PROBE_DURATION = 4.0
MAX_PROBE = 10.0


class ProbeStop(RuntimeError):
    """Machine-readable reason; no private device or process identifiers."""


def require_sample(sample):
    for key in ('available_ram_bytes', 'free_disk_bytes', 'tree_rss_bytes', 'active_job_processes'):
        if type(sample.get(key)) is not int or sample[key] < 0:
            raise ProbeStop('invalid-counter:'+key)
    if sample['available_ram_bytes'] < MIN_HOST_RAM:
        raise ProbeStop('host-ram-reserve')
    if sample['free_disk_bytes'] < MIN_DISK:
        raise ProbeStop('host-disk-reserve')
    if sample['tree_rss_bytes'] > MAX_RSS:
        raise ProbeStop('windows-rss-budget')
    return sample


def run_probe(backend, clock=time.monotonic, sleep=time.sleep):
    """Backend owns only its newly created job; always request and verify cleanup."""
    started = clock()
    samples = []
    gaps = []
    reason = None
    cleanup = 'unverified'
    launch_time = None
    last = None
    try:
        before = require_sample(backend.sample())
        last = clock()
        samples.append(before)
        if before['active_job_processes'] != 0:
            raise ProbeStop('job-not-empty-before-launch')
        if last-started > MAX_GAP:
            raise ProbeStop('initial-sample-deadline')
        launch_time = clock()
        backend.launch()
        while True:
            if clock()-started > MAX_PROBE:
                raise ProbeStop('probe-deadline')
            sample = require_sample(backend.sample())
            now = clock()
            gap = now-last
            gaps.append(gap)
            samples.append(sample)
            last = now
            if gap > MAX_GAP:
                raise ProbeStop('sample-gap-exceeded')
            if sample['active_job_processes'] == 0:
                raise ProbeStop('owned-worker-exited-before-cleanup')
            if now-launch_time >= PROBE_DURATION:
                break
            sleep(min(TARGET_GAP, max(0.0, PROBE_DURATION-(now-launch_time))))
        if max(s['active_job_processes'] for s in samples) < 2:
            raise ProbeStop('descendant-not-observed')
    except ProbeStop as exc:
        reason = str(exc)
    except (OSError, ValueError, RuntimeError, TypeError, KeyError):
        reason = 'native-monitor-operation-failed'
    finally:
        try:
            cleanup = 'verified-empty' if backend.cleanup() else 'unverified'
        except (OSError, ValueError, RuntimeError, TypeError):
            cleanup = 'unverified'
        if cleanup != 'verified-empty':
            reason = reason or 'cleanup-unverified'
    # Record the final reserve and RSS independently of active job sampling.
    try:
        after = require_sample(backend.sample())
        samples.append(after)
        if after['active_job_processes'] != 0:
            cleanup = 'unverified'
            reason = reason or 'job-not-empty-after-cleanup'
    except (ProbeStop, OSError, ValueError, RuntimeError, TypeError, KeyError):
        reason = reason or 'post-sample-failed'
    elapsed = clock()-started
    if elapsed > MAX_PROBE:
        reason = reason or 'probe-deadline'
    def extremum(key, fn):
        return fn(s[key] for s in samples) if samples else None
    return {
        'kind': 'C2.1-native-windows-monitor-probe-not-formal-execution',
        'status': 'MONITOR-PROBE-PASS' if reason is None else 'STOPPED',
        'reason': reason,
        'formal_gates': 'NOT RUN',
        'sample_count': len(samples),
        'max_active_sample_gap_ms': round(max(gaps)*1000, 3) if gaps else None,
        'sampled_peak_windows_tree_rss_bytes': extremum('tree_rss_bytes', max),
        'minimum_host_available_ram_bytes': extremum('available_ram_bytes', min),
        'minimum_host_free_disk_bytes': extremum('free_disk_bytes', min),
        'maximum_owned_job_processes': extremum('active_job_processes', max),
        'cleanup_status': cleanup,
        'cleanup_detail': getattr(backend,'cleanup_detail',None),
        'elapsed_ms': round(elapsed*1000),
    }
