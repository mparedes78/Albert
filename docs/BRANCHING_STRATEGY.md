# AlbertIQ — GitFlow

Effective from CORE-004, agreed on 2026-12-30.

| Branch | Purpose | Flow |
|---|---|---|
| main | Stable checkpoints and releases | Release or hotfix integration only |
| develop | Integration of accepted development | Reviewed feature merges |
| feature/* | Functional changes | Branch from develop; PR into develop |
| research/* | Research and experiments | Branch from the relevant agreed baseline; review before integration |
| release/* | Release stabilization | Branch from develop; merge into main and develop |
| hotfix/* | Urgent stable corrections | Branch from main; merge into main and develop |

Research branches are an AlbertIQ extension to GitFlow. Research evidence
does not automatically qualify implementation code for Core integration.
Use scoped changes, reproducible tests, English documentation and commit
messages. Inspect the staged diff and preserve unrelated local files.
Do not commit private evidence or credentials.

Initial branches reported published: main, develop and
feature/CORE-004-actor-runtime, all based on e8f5dbc.
Use pull requests and automated verification; repository-side branch
protection and CI enforcement have not yet been configured or verified.
