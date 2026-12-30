# EXP-002 — Phase C2.2A: Windows provider lifecycle integration

Status: offline implementation and fixture checks PASS, target real-provider diagnostic NOT RUN. Owner approved C2.2A implementation. C2.1 synthetic target diagnostic passed before this refactor (see PHASE_C2_1_TARGET_RESULT.md). No experimental acceptance gate executed.

## Reuse and implementation

Reuse `WindowsJob` (creation-time Job Object association, verified membership, bounded root/empty-job cleanup), C1 Windows read-only CIM inventory script and NVIDIA selective CSV/decimal parser; no installed dependency, compiler, privilege elevation, service, network interface or arbitrary command interface. Shared launch helper now optionally uses `PROC_THREAD_ATTRIBUTE_HANDLE_LIST` with only stdin NUL and two output pipe handles; the job handle is not inherited. Native Windows anonymous pipes are drained using PeekNamedPipe and bounded reads. Separate stdout and stderr buffers are limited to 1 MiB combined; do not emit raw provider text, UUIDs, command paths, stderr or process IDs. `supervise` can return bounded stdout only in memory to a future trusted collector. Fixture tests verify scoped handle inheritance and mock OS semantics; native Windows pipe/handle behavior has not yet been exercised.

Sequential fixed diagnostic: NVIDIA selective CSV (initial free-VRAM guard), Windows CPU, installed RAM, available RAM, OS, backing-volume storage, NVIDIA selective CSV again (post reserve). Each provider gets its own unnamed Job Object. Existing `windows_inventory.ps1` is not modified; no execution-policy bypass. Real job must exit naturally, have root exit code 0, closed/drained pipes, empty job, and verified cleanup. If a descendant lingers or a bound fails, stop and clean only the owned job. A forced cleanup cannot convert a provider failure into a pass. No provider retries; membership-churn sample retries are counted and capped by the existing one-second coverage deadline. A provider not observed active is inconclusive and STOPPED, not assigned a fabricated RSS measurement.

## Acceptance of diagnostic (not the experiment)

- Seven successful provider invocations, including two NVIDIA guards; no missing required fields on the checked subset. At least one active owned process sampled per provider.
- Per-provider elapsed <=15 s including setup and two-second cleanup budget, full host diagnostic <=60 s, combined pipe output <=1 MiB per provider, sample gap <=1 s, target cadence 250 ms, sampled monitor + job member working-set sum <=128 MiB, host available physical RAM >=4 GiB, host backing disk free >=10 GiB, dedicated GPU memory free >=1 GiB in both NVIDIA queries.
- Natural empty job, exit 0, `cleanup_status: verified-empty` for every provider; integrity checked on compact sealed evidence. Retain STOPPED evidence; no blind retries. Counts and times remain samples, not continuous measurement proof. API operations are synchronous; overruns fail rather than claim hard real-time interruption. Final cleanup sample is recorded separately from active sampling gap.
- Do not aggregate host and guest hardware; diagnostic uses the C1 verified target and backing drive, but does not redo WSL registration/reconciliation. Actual provider version pinning, power/AC context, related host-context query, full capture-level monitor coverage, WSL guards, interval/coverage of VRAM guards, source evidence references and freshness, formal privacy export and T01–T07 evaluation remain C2.2B/C2.2C work. Shared system service processes are not included in RSS; no claim of full native/guest coverage. The diagnostic is read-only, not a snapshot dataset and not a placement or performance benchmark.

## Offline tests

37/37 contract, 48/48 adapters, 55/55 integration = 140/140; 23 new integration fixtures. Coverage includes fixed stdout/stderr handles and launch order, bounded pipe reads/EOF, combined cap, reserve/timeout/lingering descendants, exit and cleanup failure, sampled gap/churn/active coverage, reused parser checks, redaction and evidence ledger. Native APIs are mocked; the actual real-provider diagnostic must be run on MAXIOMEN. Full log C2_2A_OFFLINE_TEST_RESULTS.txt. The C2.1 source/refactoring regression also requires rerunning the fixed synthetic probe once before the real diagnostic (preserve new evidence).

## Target instructions (after owner review)

Apply the source-only patch and run the three WSL test suites. Then, in native PowerShell, select the already-installed executable (exclude the Store alias):

```powershell
$p = Get-Command python.exe -CommandType Application -All -ErrorAction SilentlyContinue | Where-Object { $_.Source -notmatch '\\WindowsApps\\' } | Select-Object -First 1
if ($null -eq $p) { Write-Output 'STOPPED: native Windows Python not found' } else {
    & $p.Source -B 'C:\AlbertIQ\experiments\EXP-002\integration\windows_job_monitor.py' --probe --backing-drive C:
    if ($LASTEXITCODE -eq 0) {
        & $p.Source -B 'C:\AlbertIQ\experiments\EXP-002\integration\windows_provider_runner.py' --probe --backing-drive C:
    }
}
```

Expected `PROVIDER-PROBE-PASS` and `Evidence integrity: PASS`, seven provider results. Windows user home `AlbertIQ/evidence/EXP-002/c2-provider/<run-id>` holds compact diagnostic reports/ledger; no raw provider output persisted. If target/backing volume changed, or if the synthetic rerun or a provider stops, review rather than retry. Report only printed diagnostic. No formal execution permission implied.

Reuse primary Win32 interfaces documented by Microsoft:
- https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects
- https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-updateprocthreadattribute
- https://learn.microsoft.com/en-us/windows/win32/api/namedpipeapi/nf-namedpipeapi-peeknamedpipe

Next: decide C2.2B after native lifecycle diagnostic feedback. Reuse the validated mechanisms inside one bounded capture session, with coverage gaps explicit and formal runner disabled until review.
