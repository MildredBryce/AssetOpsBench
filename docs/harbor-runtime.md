# Harbor runtime setup

AssetOpsBench provides industrial MCP servers and data-loading support. Harbor supplies task execution, agent lifecycle, container orchestration, artifacts and verifier invocation. This change replaces the legacy runners; old agent, evaluator and provider-router CLI commands are no longer installed.

Run the following commands from the repository root. Prerequisites: Python 3.12+, uv, Docker and Docker Compose. Task packages, data and model checkpoints are supplied separately.

## Install

```sh
uv sync --locked --python 3.12
uv venv .venv-harbor --python 3.12
uv pip install --python .venv-harbor/bin/python -r runtime/requirements-host.txt
```

The domain package does not install Harbor, Stirrup, LiteLLM, Torch or Transformers. Scientific development dependencies are optional (`uv sync --extra tsfm`); container builds use separate locks.

```sh
docker build -f runtime/base/Dockerfile -t assetopsbench/runtime:base .
docker build -t assetopsbench/runtime:tsfm runtime/tsfm
docker build -f runtime/tsfm/Dockerfile.server -t assetopsbench/server:tsfm .
docker run --rm --network none assetopsbench/server:tsfm python /srv/check_server.py
```

The scientific image is validated on Linux aarch64/CPU. Validate a separate dependency lock before using another platform. Builds require package/image registry access. The lightweight image contains server code. `assetopsbench/runtime:tsfm` is a scientific dependency base; `assetopsbench/server:tsfm` layers in domain servers and loader schemas and defaults to the TSFM HTTP server. Neither image adds task packages, model checkpoints or datasets. Existing public source fixtures remain unchanged and are excluded from the domain wheel.

## Run your task

Supply an ordinary Harbor task directory containing `task.toml`, `instruction.md`, environment configuration and independent verifier:

```sh
.venv-harbor/bin/harbor run -p /path/to/task -a oracle --jobs-dir /path/to/jobs
```

Harbor 0.25.0/schema 1.4 is the compatibility target. Task owners supply their own data, checkpoint resources, reference solution, service initialization and success criteria. No benchmark task conversion or new scoring policy is included here.

The built-in HTTP launcher serves IoT, utilities, work orders, failure-mode/sensor relations, vibration or TSFM. Run `uv run aob-mcp-server --help` for options. For Compose access, pass the matching `--allowed-host` value to the server launcher. Configure task-owned database connections and explicitly mount shared storage and resources. Customer MCP servers use normal Harbor MCP declarations and Compose services; they do not register with this launcher or need CouchDB.

Declare each task service through Harbor rather than an AssetOpsBench registry. For example, an existing task may declare its separately configured WO service in `task.toml`:

```toml
[[environment.mcp_servers]]
name = "wo"
transport = "streamable-http"
url = "http://wo-mcp:8000/mcp"
```

The task's Compose service must actually launch that server, expose the matching internal port and configure its database/readiness policy. Customer services can use a different implementation, image or backend. No customer task package is created by this guide.

If tools exchange files, explicitly mount the same trial-local directory at the same path in participating containers. Remote servers need explicit artifact transfer: their file paths are not automatically local paths. Give each trial isolated mutable state and scope credentials to the service or agent needing them.

The [optional Stirrup adapter](../agents/stirrup_agent/README.md) executes code inside the main task container and spills large MCP responses to durable files before model input. Other Harbor agents retain their own output policies.

## Verify

```sh
uv run pytest src/servers/wo/tests src/servers/iot/tests src/servers/utilities/tests src/servers/fmsr/tests src/servers/vibration/tests src/couchdb/tests -q -k 'not integration'
```

For offline scientific/planner tests, first build the scientific dependency base above, then:

```sh
docker build -f runtime/tsfm/Dockerfile.tests -t assetopsbench/runtime:scientific-tests runtime/tsfm
docker run --rm --network none -v "$PWD:/work" -w /work -e PYTHONPATH=/work/src:/work assetopsbench/runtime:scientific-tests pytest src/servers/tsfm/tests tests -q -k 'not integration'
```

Adapter tests use the separate environment documented in the [adapter guide](../agents/stirrup_agent/README.md). See the [CI workflow](../.github/workflows/harbor-runtime.yml) for the maintained packaging and server-startup gates. Live database tests need a configured disposable service. No real-model performance, customer authentication or remote CI execution is certified by local unit tests.

Historical reports, notebooks and existing public examples remain at their original paths; they describe earlier interfaces and are not newly certified clients.

## Compatibility and historical workflows

This version replaces the legacy agent, provider-router, benchmark and evaluation runners. Use Harbor agents or the optional native adapter, and task-owned verifiers. Earlier launch commands are not available on current main. Historical reports, notebooks and publication-specific implementations remain references for their original versions; do not compare results across different task/resource/scoring contracts without checking equivalence.

See the [documentation index](README.md), [MCP tool reference](mcp-servers.md), [data guide](data.md) and [verification guide](evaluation.md). Return to the [project overview](../README.md) or read the [contributor instructions](../INSTRUCTIONS.md).
