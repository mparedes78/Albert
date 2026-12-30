# PROB-006 — POC resource-scope interference

Date: 2026-12-26 | Status: OPEN — isolated workaround verified by owner, permanent architecture not selected.

Source: [POC-001 Computer handoff](../ALBERT_COMPUTER_MODULE_RESEARCH_HANDOFF.md), section 5. H4.6-B-Runtime opt-in trim, MAXIOMEN Windows/WSL2. This operational problem is not a new EXP-002 gate failure and does not reopen the closed POC.

## Observed / expected
Expected: an authorized hardware diagnostic obtains fresh bounded resource observations or reports a truthful failure while resident STT/LLM remain part of the interaction session. Actual: recognition and written confirmation succeeded; hardware diagnostic STOPPED, reason guest-collector-rss-budget, host_reason null. Guest collector measures caller process tree with 128 MiB limit, and the same Python process contains the resident STT child (reported worker RSS 905322496 bytes on that turn). Source behavior is consistent with accounting interference; exact rejected tree sample not supplied. No fabricated current values returned.

Separate risk: Qwen3 8B resident 5.3 GB 100% GPU, context 2048; later NVIDIA unreserved free VRAM sample 473 MiB (< existing 1 GiB threshold). Not the recorded cause of the RSS stop, not a simultaneous attributed sample. Earlier inference timeout at 45072 ms and later isolated 3.24 s classification are observed; timeout cause not established.

## Reversible observed workaround
Owner stopped Qwen and issued deterministic text-only hardware query without a resident STT child in its process tree; success (Windows available 16.03 GiB, WSL 14.73 GiB, GPU free 5.55 GiB). Values are point-in-time, not reservations, and overlapping RAM views are never added. This combined isolation/unload test does not individually attribute each resource or prove integrated recovery. Existing limits and source stay unchanged.

## Follow-up (pending design review)
Compare scoped isolated diagnostic/agent process to in-process collection and independent node-level accounting under resident workloads. Establish ownership, child cleanup/cancellation, per-task vs whole-node resources, shared-device attribution, no duplicate effects, resource admission and bounded failure reporting. Consider separate minimal read-only telemetry for scarce resource cases only if justified; do not relax EXP-002 experimental guards. Record exact rejected sample and measure guard behavior under separate RSS and VRAM variation if later approved. Link RES-001.03/.06/.07/.11, RES-003.07/.10, EXP-003 scoped resource design and future Computer integration. No source modification or blanket permission to use EXP-002 outside its existing qualified acceptance.
