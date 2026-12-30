# EXP-002 — Node Capability Discovery
**Design protocol:** 0.1.0-draft  
**Research baseline:** AlbertIQ Research v0.1.7-draft  
**Baseline archive SHA-256:** f6d0831ab42bb5a431a0768fbe9ccc8e8a8c5dfa78d27c840472ba35cfe95afe  
**Status:** PROPOSED — owner review required; implementation and execution are not authorized.  
**Date:** 2026-12-21

## 1. Objective and scope

H1: A logical node can publish a reproducible, versioned, backend/model/kernel-neutral capability snapshot using bounded, read-only existing interfaces, distinguishing physical backing, visible capacity, observed availability, constraints and uncertainty. H1 fails for this environment if mandatory inventory cannot be represented accurately or mandatory gates fail. No performance advantage, placement feasibility, portability or distributed operation is assumed.

Research Node 001: MAXIOMEN, Windows 11 host and existing Ubuntu WSL2 execution context. One physical host, not two independent nodes. No additional hardware, network discovery, persistent service, scheduler, privileged execution, model loading, inference benchmark, driver/kernel change, package download or configuration mutation.

### Inherited evidence and boundaries

- EXP-001 remains Accepted with Limitations; preserve its complete closure, original protocol, results, negative evidence, manifests and prior checkpoints.
- Targeted hybrid pp512 replacement CV 6.198% passed its narrow repeatability criterion; mixed matrix 10.685% remains inconclusive. Do not combine cohorts or infer universal performance from hardware.
- T07 fixed response replay 63/63 valid; not general model quality. T01 full provenance and T06 shared-memory attribution remain limited.
- Historical host: 32 GiB installed memory, 16 physical/16 logical processors (6 P/8 E/2 LP-E), NVIDIA RTX 5070 Laptop, reported 8151 MiB dedicated VRAM. Guest historically reported 16 virtual CPUs and 15 GiB RAM without P/E distinction. These are prior observations, not new measurements.
- Historical OpenMP and CUDA library-discovery mitigations WA-001/WA-002 are runtime/environment-specific, not permanent node characteristics. WA-004 is an EXP-001 monitoring envelope, not general capacity.
- Raw EXP-001 evidence remains private on MAXIOMEN; supplied archive contains transcriptions. No new EXP-001 run is requested.

## 2. Research review and reuse decision (proposed)

| Existing mechanism | Coverage | Decision / limitation |
|---|---|---|
| Windows CIM/WMI, native power reporting | Physical topology, installed memory, OS and power context | Reuse the allowlisted parts of scripts/EXP-001_T01_Inventory.ps1; exclude private fields. |
| Linux native lscpu, /proc/meminfo, filesystem statistics, sysfs, process affinity and cgroup v2 | Guest-visible hardware, dynamic state, execution limits | Initial adapter using already installed commands/interfaces. Resolve actual process cgroup and ancestors, distinguish unlimited from inaccessible. |
| NVIDIA nvidia-smi selective CSV (NVML-backed) | GPU visibility, memory, driver version, optional telemetry | Reuse existing EXP-001 queries first. WSL query gaps explicit; never equate driver compatibility version with installed toolkit. |
| hwloc | Portable topology, locality and accelerator discovery | Preferred candidate for future topology abstraction, compare if installed; no new dependency or deployment in EXP-002 without change approval. |
| psutil | Portable resource observations and process metrics | Reuse if already installed; otherwise native mechanisms, no install. Cross-platform available-memory semantics differ. |
| Existing runtime device enumeration | Backend-reported device visibility | Optional read-only corroboration using already present, pinned tool; omit if it would initialize workload/context or violate bounds. Historical llama.cpp evidence remains reference-only. |
| Kubernetes Node / Node Feature Discovery | Separation of capacity/allocatable and extensible hardware labels | Architectural reference, not deployed. Labels not a substitute for timed observations. |
| JSON Schema Draft 2020-12 | Structural validation | Proposed canonical dialect; use an existing compatible offline validator if present. If absent, pause for owner-approved dependency resolution rather than claiming schema validation. Cross-field semantic validation remains necessary. |

Primary documentation reviewed (accessed 2026-12-21):
- https://www.open-mpi.org/projects/hwloc/
- https://psutil.readthedocs.io/stable/
- https://learn.microsoft.com/en-us/windows/win32/cimwin32prov/win32-processor
- https://learn.microsoft.com/en-us/windows/desktop/cimwin32prov/win32-operatingsystem
- https://learn.microsoft.com/en-us/windows/wsl/wsl-config
- https://docs.nvidia.com/deploy/nvidia-smi/
- https://docs.nvidia.com/cuda/wsl-user-guide/index.html
- https://www.kernel.org/doc/html/latest/admin-guide/cgroup-v2.html
- https://kubernetes.io/docs/reference/node/node-status/
- https://kubernetes-sigs.github.io/node-feature-discovery/master/reference/worker-configuration-reference.html
- https://json-schema.org/draft/2020-12

Source documentation establishes candidate interfaces and semantics, not their availability on the present node. Actual versions, licenses, dependency provenance and coverage must be recorded before implementation. Reuse existing inventory helpers and measurement infrastructure; prefer a small normalization layer over a general monitoring agent.

## 3. Architecture

    Existing host / guest / device / optional runtime providers
                       |
                  Read-only adapters
                       |
             Normalization and reconciliation
                       |
       Versioned capability snapshot + evidence references
                       |
              Offline validation and review

The provider boundary isolates OS and vendor APIs. Host/guest/device relationships are described explicitly; no resource pooling or scheduler. A future control plane owns authorization, reservation, workload matching and membership. Capability reports are observations, not promises, leases, attestations or authority to execute.

## 4. Proposed capability contract — 0.1.0-draft

This is the normative design-level field and semantic specification for review, not an implemented schema or API. JSON Schema 2020-12 artifact and validator will be produced only after approval.

### 4.1 Envelope and entities

| Required field | Type | Meaning |
|---|---|---|
| schema_version | string | Exact contract version, initially 0.1.0-draft |
| snapshot_id | string | Unique run-local opaque snapshot identifier |
| node_id | string | Stable project-assigned opaque logical identity; not hostname or hardware serial |
| execution_context_id | string | Active context reference |
| collection_started_at, collection_finished_at | RFC 3339 UTC strings | Collection window, not atomic state |
| entities | array | Identified physical hosts, execution contexts, devices, resource pools and software components |
| observations | array | Typed scoped facts, state and constraints |
| providers | array | Provider ID, version/status, collection scope, timing, evidence reference |
| extensions | object | Optional namespaced platform/backend-specific data |

Each entity has id, kind, and optional parent_id; context has backing_host_id; device views reference backing_device_id when positively reconciled. Resource pools specify resource_kind, backing_pool_id or explicit unresolved backing relationship. Device visibility is a relation, not proof of exclusive ownership. If two views cannot be confidently linked, mark their relationship unresolved and prohibit summing them. Host capacity and guest visible capacity are separate views of a shared pool, never additive. Windows and WSL GPU views may reference one physical device; guest virtual CPU count never implies distinct physical cores or their P/E mapping. Use configured local aliases rather than export hardware identifiers; private reconciliation evidence may use device identifiers only when necessary and redacted before export. Stable project IDs are configuration, not asserted cryptographic identity.

### 4.2 Observation record and semantics

Each observation requires subject_id, metric, category (static|dynamic|constraint), scope (physical_host|execution_context|device|resource_pool|software_component), status, unit, provider_id, observed_at and evidence_ref. A known observation carries typed value; all non-known status observations have null value and machine-readable reason_code. Optional source_field, source_unit, sample interval, provenance (observed|derived|reported), derivation and dependencies when derived. All dynamic observations have valid_until; stale is evaluated against an explicit evaluation time, not by rewriting raw evidence.

Status: known, unknown (not established), unavailable (provider/device not accessible now), unsupported (provider explicitly cannot report), error (malformed/timeout/permission issue with reason), conflict (comparable observations disagree, preserve both originals). Staleness is an independent freshness property. Known zero/false is not absence. Missing auth, probe or library never proves unsupported hardware. A mandatory field may explicitly be unknown only if its gate permits it; schema validity alone is not experiment success.

Numeric capacities and storage use nonnegative integer bytes; counts use integers; durations ms; sampled percentages finite 0..100; temperatures degrees Celsius; frequencies Hz. Convert source units explicitly (MiB = 1048576 bytes; KiB = 1024 bytes when source confirms). Reject non-finite numbers and invalid timestamps. Distinguish observations, declared settings and derived constraints. Capability support and observed availability are independent; the existence of a binary is not proof of execution, nor a compatible driver report proof of toolkit or accelerator usability.

### 4.3 Core metric catalog

| Category | Metrics / value semantics |
|---|---|
| Static | cpu.architecture, cpu.isa_features (known context-visible list), cpu.physical_cores (physical scope), cpu.logical_processors (physical scope), cpu.visible_processors (guest scope), memory.installed_bytes, memory.visible_total_bytes, accelerator.kind, accelerator.vendor, accelerator.model, accelerator.dedicated_memory_total_bytes, storage.visible_total_bytes, software.os_family/version, software.kernel_version, software.backend_id/version/support_status, software.driver_version |
| Dynamic | memory.available_bytes (provider-defined reclaimable/available semantics), accelerator.dedicated_memory_free_bytes, accelerator.utilization_percent (optional), storage.available_bytes (explicit volume/context), cpu.utilization_percent (optional, interval recorded), power.profile (observed or operator-reported), accelerator.temperature_celsius (optional) |
| Constraint | cpu.affinity_count, cpu.quota (finite rational core equivalent or explicit unlimited), memory.hard_limit_bytes, memory.current_charge_bytes, memory.swap_limit_bytes, device.access (visible/denied/unknown), backend.visibility (enumerated/not enumerated/unknown), policy.reserve_bytes, policy.allowed_workload_classes (optional declaration) |

Hardware capacity, accessible capacity, measured free/available and policy-adjusted headroom are distinct. An unlimited setting is an explicit typed bound, not zero, null or infinity. Backend namespaces are extensible (e.g., CUDA, ROCm, Vulkan or CPU) and optional; no CUDA field may be mandatory in the platform-neutral core. No inference throughput, context size, model fit or per-process GPU memory attribution is inferred from this inventory. Physical backing disk and guest filesystem free values are not interchangeable. Host-wide shared GPU memory is not dedicated VRAM or additional independent memory. Headroom, if derived in a later experiment, must keep policy reserves, concurrency uncertainty and overlapping pools explicit.

### 4.4 Validation, compatibility and freshness

Core field names/types and units stable within a compatible contract revision; incompatible semantics require new major version once stable. Draft 0.x revisions may break compatibility and must be explicitly selected. Unknown schema versions rejected by initial validator with clear error. Namespaced extension keys are opaque to base validation; reject misspelled unknown core fields. No remote schema resolution; pin validator and schema locally. Referential integrity, no cycles in backing graph, uniqueness, status/value consistency, min/max, scope and timestamps checked in addition to JSON schema. Same compatible input fixtures normalize identically except allowed IDs/timestamps/provenance.

Proposed freshness: 30 seconds from each dynamic observation for RAM/VRAM/disk availability and policy-relevant resource state. This is a conservative experimental reporting threshold, not a scheduler SLA. Static observations remain historical until re-inventory; never imply immutable capability. Treat stale readings as unusable for present availability; do not fill them from historical EXP-001 values. Snapshot may include stale observations if collection is slow; mark them accurately at evaluation.

## 5. Procedure (future, subject to approval)

1. Owner approves this protocol or revisions; record baseline identity and freeze test matrix and proposed limits. Separate permission to execute after implementation readiness review.
2. Inventory only already available providers and validator, pin executable versions, access context, platform/driver dependencies and licenses. If required tooling is absent, stop for approval. Keep host and guest read-only, same configuration throughout; record actual AC/power profile, background workloads and time source. No Performance mode requirement for this inspection.
3. Implement minimal adapters/normalizer using existing helpers and stable schemas. No service. Offline fixtures first: valid host, guest and device records; absent provider; malformed/unit-invalid data; ambiguity; stale data; alternate-platform synthetic fixture; extension/unknown-version cases. Verify failures without modifying real devices or settings.
4. Collect three sequential full MAXIOMEN snapshots under ordinary conditions, 10 s between completed collections, with independent start/end timestamps and per-provider duration and result. Compare stable fields and reconcile contemporaneous observations; label source/locks/permissions. Do not load models or stress resources to create variation; use fixtures to exercise changes. Do not discard or retry failed samples without a documented amendment.
5. Validate offline, measure collection and validation overhead, preserve outputs, record gate dispositions. Report limitations, portability assumptions and unresolved discrepancies. No claim about a second physical node.

## 6. Automated acceptance matrix (proposed)

All mandatory fixture cases must pass; all three observed snapshots must validate, remain within budget, and represent required minimum inventory. Tests are planned, none executed.

| ID | Test and mandatory gate |
|---|---|
| EXP002-T01 | Host/guest/device graph: exactly one physical host across the three runs; stable logical identity, valid references, unchanged topology absent documented configuration changes; no double counting. Ambiguous backing fixture must preserve unknown and forbid aggregation. |
| EXP002-T02 | CPU arch, guest-visible ISA/count, physical topology count, host installed RAM, guest visible RAM, guest OS/kernel, GPU model/device visibility and dedicated total, and storage volume capacity present as known in intended scope in each run. Stable counts/identifiers/normalized capacities agree exactly across comparable stable samples; differing semantics not compared. Software/backend support is known, explicitly unsupported or unknown with evidence; no compulsory inference invocation. |
| EXP002-T03 | Host/guest available RAM, applicable GPU dedicated free, filesystem available bytes, timestamps and source/scope are present in three snapshots. Values nonnegative and <= comparable total; valid_until = observation UTC + 30 s. Missing optional telemetry explicit. Fixtures verify zero, false, unlimited, stale at boundary, invalid future/reversed timestamps, nonfinite/out-of-range values. If required reserve telemetry cannot be obtained, do not proceed with affected run. |
| EXP002-T04 | Match host/guest GPU views through reliable evidence or mark unresolved; same-device dedicated total comparison uses exact normalized bytes only where source definitions agree (otherwise not comparable); neither dynamic measurements at different times nor installed vs visible RAM are required to be equal. Reconcile CPU physical vs virtual, cgroup/affinity constraints if exposed, backing storage and shared GPU memory explicitly. Conflicting fixture retains original sources and flags conflict. Unresolved required GPU identity or mandatory comparable conflict => INCONCLUSIVE, not PASS. |
| EXP002-T05 | Fixtures for missing executable, permission error, unsupported field, absent device, malformed CSV/JSON, nonfinite/negative values, timeout, stale and conflicting readings. 100% expected status/reason and no fabricated values or unbounded waits; invalid input rejected or explicitly classified. No real hardware fault injection. |
| EXP002-T06 | Three snapshots and fixture suite: schema + semantic validators pass all positive cases and reject all negative cases; deterministic normalization of fixed fixtures; source/version/scope/timing/raw evidence reference present for each known observation. All budget and evidence-integrity gates satisfied. Record actual latency min/median/max and peak sampled resources; no performance comparison to EXP-001. |
| EXP002-T07 | Public/export snapshot passes allowlist privacy review: no raw hostname, account names, serial/UUID/MAC/IP, home directory or sensitive environment strings, model paths or credentials. Synthetic alternate-platform fixture validates without NVIDIA/Linux fields; unknown schema version rejected, opaque namespaced extension accepted. This demonstrates contract shape neutrality only, not operational portability. |

Gate dispositions: PASS, FAIL, INCONCLUSIVE or NOT RUN with rationale. Any mandatory FAIL prevents acceptance; missing mandatory evidence or unresolved conflict gives INCONCLUSIVE. Qualified acceptance or rerun needs explicit owner decision, retaining earlier failures and results.

## 7. Proposed resource envelope

These are unmeasured design limits, not universal operating requirements; approve before implementation. Preserve EXP-001 host/guest safety reserves where relevant without carrying its inference-specific allocation profile into this experiment.

- Full normalized collection <=60 s wall clock; individual provider invocation <=15 s including bounded cleanup, within overall deadline. No persistent process. Validator and fixture suite <=60 s total.
- Standardized snapshot <=1 MiB; raw evidence + fixtures + logs <=30 MiB per full experiment; no downloads, no new model/artifact allocations.
- Collector process tree peak sampled RSS <=128 MiB per context (including adapter subprocesses; record measurement method/coverage; shared-page sum is conservative). No model/GPU compute context creation or intentional VRAM allocation. Report host RAM/guest RAM/GPU changes as observations, not process attribution.
- Maintain host available RAM >=4096 MiB, guest MemAvailable >=2048 MiB, host and guest free disk >=10 GiB, dedicated VRAM free >=1024 MiB if probing GPU; avoid experiment-driven paging. Check preflight and postflight; sample critical available-memory state at <=1 s interval during collection where feasible; inability to monitor mandatory guard => stop affected operation. Any observed reserve breach, timeout, OOM or unwanted mutation stops the run; retain partial evidence. Sampling is not proof of no transient breach.
- No benchmark, forced power-profile change, thermal stress, external service, privileges, build/install or purchase.
- Record own-code line/module count and reused commands/libraries; minimize new modules and justify dependencies. No premature hard LOC quota.

## 8. Evidence and documentation plan

Future evidence directory: evidence/EXP-002/<unique-run-id>/, containing a run manifest (protocol, schema, provider versions and hashes when available, hardware/context aliases, configuration, UTC timestamps, actual power context), private allowlisted/raw source extracts, normalized snapshots, fixture results, gate results, overhead log, discrepancies, deviations, and SHA-256 manifest. Hash after completion; verify before analysis. Raw evidence never exported by default; public snapshot and evidence references contain only opaque identifiers and approved fields. Integrity does not establish measurement truth.

After owner approval, synchronize docs/DECISIONS.md (provisional design decision and migration boundary), RESOURCE_BUDGETS.md, TECHNOLOGY_CANDIDATES.md, EXECUTION_PLAN.md, RESEARCH_ROADMAP.md, WORK_PLAN.md, CHANGELOG.md and EXP-002 proposal/protocol. Record dependencies and licenses in docs/compliance/DEPENDENCY_REGISTER.md and THIRD_PARTY_LICENSES.md as applicable. Preserve v0.1.7-draft and EXP-001 intact; no new release number assigned today. After execution record negative results, acceptance and limits separately. EXP-003, remote execution and membership remain out of scope.

## 9. Owner review and limitations

Approve the local single-node design, proposed capability contract, seven gates, freshness and resource limits; or revise them. In particular, hwloc/psutil remain conditional on existing availability; no new tooling installed without separate permission. Formal schema and automated collector/tests are pending implementation approval. A separate readiness review should authorize execution on MAXIOMEN.

No tests, provider probes or implementation have been performed for EXP-002. Results, conclusions and actual resource consumption are pending. The protocol establishes neutral semantics; native Linux, other drivers, kernels, architectures, independent physical nodes and workload placement are not yet validated.
