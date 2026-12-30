# EXP-002 — Phase C2.1: Native resource monitoring and process lifecycle

Status: offline implementation and mocked/synthetic checks complete; native target diagnostic NOT RUN. EXP002-T01–T07 remain NOT RUN. This is not a formal runner and does not replace the approved experimental protocol.

## Reuse decision

C1 already checks guest RSS, guest RAM and disk and performs pre/post host reserve checks using fixed read-only providers. Its Linux process-group cleanup had an edge case: polling/reaping an exited group leader first could leave a descendant holding its pipes. This patch checks the unreaped process state before signalling the dedicated group. It does not establish cleanup of Windows interop children or Linux processes that escaped the group.

For Windows, use OS-managed Job Objects via the standard-library `ctypes` binding of an **already installed native Windows Python 3.8+**. No third-party dependency, compilation, privilege elevation, installation or system configuration change. Availability of native Python is unverified. If absent, stop; do not use the Microsoft Store execution alias or install anything without design approval.

A fixed synthetic Python sleeper spawns one fixed sleeping descendant. The native controller creates an unnamed job with kill-on-close enabled, assigns it atomically at process creation via `PROC_THREAD_ATTRIBUTE_JOB_LIST`, verifies membership before resuming the suspended worker, samples the controller and job members, then terminates only that job and verifies that it is empty and the root has exited. No arbitrary command interface and no real providers executed during this probe. PID membership is verified before reading RSS; a changing/incomplete member list fails the sample. The job handle is not inherited. The probe does not claim attribution of shared system services.

## Limits and diagnostic acceptance

- Target: MAXIOMEN, existing native Windows Python only, drive from verified C1 metadata (C: in the accepted preview).
- 4-second sampled diagnostic window, 250 ms target cadence, maximum observed completion-to-completion gap <=1 second, including launch delay; probe deadline 10 seconds, cleanup poll bounded to 2 seconds. Timing overrun stops the diagnostic; native synchronous API calls have no hard asynchronous interruption guarantee. The fixed workers self-exit after 12 seconds even without a functioning supervisor.
- Host available physical memory >=4 GiB, backing-volume free space >=10 GiB, sampled monitor + owned job working-set sum <=128 MiB, at least two job processes observed, verified empty job after cleanup. Check pre/post and in each sample. Evidence volume reserve checked before persistence.
- `GlobalMemoryStatusEx.ullAvailPhys` is the native available physical memory counter; do not silently equate it to the earlier CIM provider's semantics. Windows working set is the RSS analogue; summing processes conservatively counts shared pages more than once. Sampling does not prove absence of transients. A sample failure stops the probe; no retries.
- The standalone diagnostic does not yet prove continuous guest/VRAM guard coverage, bounded output from real Windows providers, cancellation during actual PowerShell/NVIDIA commands, or the full 60-second collection and 15-second provider envelopes. Integrate and validate those in C2.2 before requesting formal execution. Windows-native Python is a conditional reuse candidate, not a mandatory architecture choice for AlbertIQ.

## Development verification (Linux sandbox)

- Contract: 37/37; adapters: 48/48; integration: 27/27 (11 existing + 16 new); total: 112/112.
- New coverage: reserve / malformed counter / gap violations, descendant observation, cleanup failure, launch failure, 64-bit structure size checks, mocked creation-time job attribute and membership, termination scoped to an owned job, Linux leader-exit regression, diagnostic evidence ledger.
- No Windows API invocation was executed in the development sandbox; ctypes ABI and calls are **not** validated on MAXIOMEN. Native diagnostic and further review are required. No claim of native cleanup PASS from mocks.
- Full local test output: `C2_1_OFFLINE_TEST_RESULTS.txt`. Prior C1 results and SHA256SUMS remain historical and unchanged; this checkpoint has a separate patch manifest.

## Target diagnostic (only after owner review)

Run the offline tests in WSL first:

```bash
cd /mnt/c/AlbertIQ/experiments/EXP-002
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s contract -q && PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s adapters -q && PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s integration -q
```

Then open **native Windows PowerShell**, not WSL. The following selects an existing non-Store Python executable; it does not install one or expose its path in the report.

```powershell
$p = Get-Command python.exe -CommandType Application -All -ErrorAction SilentlyContinue | Where-Object { $_.Source -notmatch '\\WindowsApps\\' } | Select-Object -First 1
if ($null -eq $p) { Write-Output 'STOPPED: native Windows Python not found; do not install' } else { & $p.Source -B 'C:\AlbertIQ\experiments\EXP-002\integration\windows_job_monitor.py' --probe --backing-drive C: }
```

If the backed volume or target changed from C1, stop and review instead of guessing. On completion, privately store sealed diagnostic JSON under the Windows user's home `AlbertIQ/evidence/EXP-002/c2-monitor/<run-id>` (separate from WSL readiness evidence). The printed report contains only measurements, reasons, methods and opaque run ID; report that output, not paths or process identifiers. Preserve STOPPED evidence; do not rerun blindly. A MONITOR-PROBE-PASS is only a native synthetic diagnostic result, not formal acceptance.

## Primary references

- Microsoft: https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects
- Microsoft: https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-updateprocthreadattribute
- Microsoft: https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-initializeprocthreadattributelist
- Microsoft: https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-jobobject_basic_process_id_list
- Microsoft: https://learn.microsoft.com/en-us/windows/win32/api/sysinfoapi/nf-sysinfoapi-globalmemorystatusex

Next: validate native availability and diagnostic, review findings, then integrate bounded real provider lifecycle, host/guest/VRAM checks and formal orchestration. Do not invoke EXP-001, load models or execute EXP002-T01–T07 until the owner separately authorizes the formal runner.
