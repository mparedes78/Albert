# EXP-001 — Intent execution research archive

This directory groups the historical root-level INTENT-E2E and STT experiments
from the imported baseline. Their identifiers, code lineage and evidence remain
part of EXP-001. They must not become accidental production dependencies.

- [007-H/I conversational review](EXP-001_007HI_Conversational_Review.md)
- [Original 007-J protocol and instructions](README-007J-original.md)
- [Current qualified evidence review](../../../docs/core/BASELINE.md)

007-J is a candidate for selective integration into Albert Core. It is still
an experimental Windows-specific runner. The original README is retained
verbatim for provenance; the current evidence review supersedes its pending
status statement.

## Existing commands

From the repository root, on the previously configured Windows target:

~~~powershell
python -B .\experiments\EXP-001\intent-execution\AlbertIQ_Intent_007J.py --teclado
~~~

This is a live guided experiment and should only be run for a defined
validation need. Its local evidence directory and tool paths are unchanged.

The existing offline regression may be run separately:

~~~powershell
python -B .\experiments\EXP-001\intent-execution\test_007j.py
~~~

The Core foundation includes an isolated authorization logging regression:

~~~powershell
python -B .\scripts\check_core_foundation.py --authorization-log
~~~

The original evidence archives stay local. Do not commit raw responses, audio,
hardware identity or private data simply to make the repository self-contained.
