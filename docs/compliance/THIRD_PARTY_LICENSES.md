# Third-party licenses — preliminary review register

No distribution clearance or complete legal audit is claimed. Verify actual release artifacts, transitive dependencies, modifications, notice and source obligations before release. Official source links as reviewed on 2026-12-21:

| Component | Upstream license indication | Primary reference | Next action |
|---|---|---|---|
| llama.cpp / GGML | MIT upstream | https://github.com/ggml-org/llama.cpp/blob/master/LICENSE | Verify b13368 license and all bundled dependency notices; retain applicable copyright and license text. |
| Qwen3-4B-GGUF | Apache-2.0 official model repository | https://huggingface.co/Qwen/Qwen3-4B-GGUF ; https://www.apache.org/licenses/LICENSE-2.0.html | Verify actual downloaded model repo/revision, original weights/quantization provenance, license/NOTICE and modification notices, patent terms. |
| Linux kernel | GPL-2.0-only with explicit syscall exception | https://docs.kernel.org/process/license-rules.html | Verify distribution/source obligations if bundling or modifying the kernel; preserve user-space boundary, assess modules and linking individually. |
| CUDA SDK/runtime/driver | NVIDIA proprietary terms; redistribution only as allowed | https://docs.nvidia.com/cuda/eula/index.html | Verify applicable version-specific EULA, CUDA 12.8 redistributable list and driver license, third-party notices and transfer conditions. Do not assume all binaries are redistributable. |
| Windows/WSL2/Ubuntu system | Multiple licenses | Vendor/distribution notices pending | Inventory environment versus shipped product; do not infer license from package filename. |
| Python and GNU libgomp | exact distribution/package license and linkage obligations pending | Local package manifests pending | Capture package versions, license texts and runtime/linkage exceptions; no distribution conclusion yet. |

Permissive licenses can allow commercial use but require notices/conditions. Copyleft does not inherently prohibit commerce; its scope and obligations depend on actual integration/distribution. Keep original and third-party licenses separate. No formal license compatibility or acquisition opinion without qualified review.
