# Data and file exchange

Tasks own their data, initialization, resource manifests and mutable state. This runtime change adds no task bank, dataset, model catalogue, checkpoint or reference-answer bundle. Existing public source fixtures remain unchanged and are excluded from the domain wheel.

## Initialize explicitly

Provide a task-specific database or fixture setup and wait for readiness before starting dependent MCP services. For the canonical loader, set `SCENARIOS_DATA_DIR` to your supplied manifest root and use `couchdb.init_data` according to its interface. Do not use destructive reset/loading as an implicit step in an agent or verifier. Seed once per trial, isolate mutable databases between trials, and avoid reseeding when launching a follow-up client or verifier.

Container images include the loader/schema code but no new task data. Supply database connection variables only to services that need them; supply model credentials to the agent. Do not copy developer dotenv files, host model caches or credentials into task builds. Model checkpoints must be explicitly provisioned and pinned by the task owner before offline execution.

## Share files across containers

Mount the same trial-local directory at the same absolute path in the agent and participating servers. The documented convention is `/workspace-share/inputs` for materialized inputs and `/workspace-share/results` for outputs; configure `TSFM_WORKDIR` and `TSFM_DATA_ROOTS` accordingly. Arrange compatible ownership and permissions. A `file://` pointer does not transfer bytes and is not a host-path mapping. Remote servers require an explicit transfer mechanism.

IoT history uses cursor paging. Combine all required pages, preserve timestamps/columns and verify row counts and checksums before passing the file to TSFM. Check that returned result-file pointers exist and contain the expected values, not only a printed summary. Plans may pass a prior step's output pointer to a dependent step.

The optional [Stirrup adapter](../agents/stirrup_agent/README.md) spills large MCP responses losslessly and gives the model bounded handles/previews. It needs writable storage and artifact collection; this behavior does not apply automatically to other Harbor agents. Configure `output_roots` for customer deliverables outside the defaults.

## Preserve evidence

Collect required output directories and relevant sidecar artifacts in the task's Harbor configuration. Persist database state or export inspectable records when a task requires a write. Server restarts must not be mistaken for new trials: stored records and shared files can persist, while in-process handles such as vibration `data_id` need reacquisition. Reconnection/readiness remains part of service orchestration.

See [runtime setup](harbor-runtime.md), [tool reference](mcp-servers.md) and [task verification](evaluation.md).
