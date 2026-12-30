# Dependency register — draft inventory

Known experimental dependencies are not the complete product SBOM. Track dependency ID, role, version/revision, source URL, checksum, declared license, notices, distribution boundary, modifications, owner and review status for each artifact. See pinned observed hashes in EXP-001_Results_20261221.md.

| ID | Component | Observed version/identity | Boundary | Status |
|---|---|---|---|---|
| DEP-001 | llama.cpp CPU/CUDA runtime | b13368 / 7b923e60a | independent executable/backend | partial hash freeze; release package and transitive audit pending |
| DEP-002 | Qwen3-4B Q4_K_M | GGUF pinned SHA-256 | separate model artifact | revision/license provenance pending |
| DEP-003 | CUDA user libraries | CUDA 12.8 package | runtime dependency | component hashes and redistribution review pending |
| DEP-004 | NVIDIA Windows driver | 621.40 observed | host platform | vendor terms/version validation pending |
| DEP-005 | WSL2/Ubuntu | kernel 6.6.114.1 / Ubuntu 24.04 | research platform | guest OS package inventory pending |
| DEP-006 | GNU libgomp | 14.2.0-4ubuntu2~24.04.2 in community CPU test | transitive runtime | verify CUDA-capable runtime too |
| DEP-007 | Python 3 and stdlib | actual host interpreter version to record | research automation | package/license inventory pending |
| DEP-008 | Windows 11 and PowerShell | host telemetry | research tooling | host component terms pending |

Planned technologies (C#, .NET, Rust, gRPC/Protobuf etc.) are candidates, not adopted product dependencies. Generate a complete SBOM from actual release inputs, not this illustrative inventory. No downloads, release packaging or new dependencies authorized by this document.
