# Contributor instructions

Use [README.md](README.md) for the project overview and quickstart, and [docs/harbor-runtime.md](docs/harbor-runtime.md) for detailed install/runtime commands. Harbor owns execution and verifier invocation. Keep industrial logic under src/servers and initialization under src/couchdb. Optional agent dependencies belong under agents, not the mandatory domain package.

Do not add task banks, datasets, model weights, trajectories, generated outputs, credentials or research artefacts as part of runtime maintenance. Preserve existing scenario/data files. Supply customer tasks and resources separately, with isolated state and independent correctness checks.

Run applicable domain, optional-agent and packaging tests. Keep task output paths explicit and shared mounts consistent. Unknown model cost must stay unknown; do not infer correctness from tool calls or completion text.
