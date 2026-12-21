# Run AssetOpsBench with Harbor

Run commands from the repository root. Prerequisites: Python 3.12+, uv, Docker and Compose. Harbor 0.25.0/schema 1.4 owns task execution and verification; legacy runners are removed. Task packages, data and model checkpoints are supplied separately.

## Install

```sh
uv sync --locked --python 3.12
uv venv .venv-harbor --python 3.12
uv pip install --python .venv-harbor/bin/python -r runtime/requirements-host.txt
```

The default package excludes Harbor, agent frameworks, Torch and Transformers. Use `uv sync --extra tsfm` only for host-side scientific development.

## Build the images you need

```sh
# Lightweight servers: IoT, utilities, FMSR, WO and vibration
docker build -f runtime/base/Dockerfile -t assetopsbench/runtime:base .

# Scientific dependency base, then the server layer
docker build -t assetopsbench/runtime:tsfm runtime/tsfm
docker build -f runtime/tsfm/Dockerfile.server -t assetopsbench/server:tsfm .
docker run --rm --network none assetopsbench/server:tsfm python /srv/check_server.py
```

Lightweight Linux/amd64 and scientific Linux/arm64 CPU builds are validated. Scientific x86/GPU needs separate validation. Builds need registry access; images do not bundle tasks, datasets or model weights.

## Configure services and CouchDB

**One CouchDB service can serve all six MCP servers in a trial.** Give participating servers the same `COUCHDB_URL` and appropriately scoped credentials. They use separate CouchDB databases:

| MCP server | Default databases |
| --- | --- |
| IoT | `asset`, `iot` |
| Utilities | `catalog` |
| FMSR | `failure_mode` |
| WO | `workorder`, `failure_code` |
| Vibration | `vibration` |
| TSFM | `model_catalog`, `feature_catalog`, `tsfm_runs`, `tsfm_plans`, task-specific result databases |

This was the all-server validation layout, not an automatically started global database. Task Compose configuration supplies CouchDB and the MCP services; images do not start or seed CouchDB. Seed once into disposable trial state, wait for database readiness, then start the MCP servers. Do not reseed when launching a client or verifier. Keep different trials isolated: use separate instances, or explicitly provision and route every database safely. Customer MCP servers can use other backends.

The HTTP launcher binds to `127.0.0.1` by default. Within an isolated Compose network, bind the service to all container interfaces so peers can reach it. Keep the port unpublished. The `--allowed-host` option checks the HTTP Host header for DNS rebinding protection. The launcher does not authenticate clients. Use an authenticated gateway for remote access.

```sh
python -m servers.http --server wo --host 0.0.0.0 --port 8000 --allowed-host wo-mcp:8000
```

Declare that service in the existing Harbor task's `task.toml`:

```toml
[[environment.mcp_servers]]
name = "wo"
transport = "streamable-http"
url = "http://wo-mcp:8000/mcp"
```

See the [79-tool reference](mcp-servers.md) for environment variables and read/write behavior. Keep database credentials only in MCP services and a separate trusted verifier; never supply them to the agent; do not bake dotenv files or host caches into images.

## Isolate the agent from CouchDB

Use `runtime/isolation/compose.yaml` as the service-network boundary for task composition. It supplies no task, data or verifier. The agent joins only `agent`; CouchDB joins only the internal `database` network; MCP servers join both. CouchDB has no published port. Agent and MCP processes run without capabilities, privilege escalation or writable root filesystems; MCP IP forwarding is disabled. Only the exchange volume is shared with the agent, never database storage, credentials, host directories or the Docker socket.

Provision a trial-scoped database member account before execution, with access only to the required domain databases. Supply separate bootstrap/admin credentials only to trusted setup; do not use them for MCP execution. The regression generates disposable credentials and empty databases, then verifies a synthetic write. For additional MCP servers, retain the same two-network placement and use their appropriate images and scoped accounts.

```sh
# Build the lightweight image first. Docker/Compose must be running.
python3 scripts/check_mcp_isolation.py
```

For all six built-in MCPs plus a synthetic customer MCP (after building the scientific server image):

```sh
docker build -f runtime/isolation/Dockerfile.customer -t assetopsbench/isolation-customer:check .
python3 scripts/check_mcp_isolation.py --full
```

The full check uses `compose.full.yaml` over the base topology, separate credentials per server and database-scoped accounts. IoT, utilities and vibration remain read-only; WO, FMSR, TSFM and customer writes are checked against stored state. Generated telemetry flows through IoT pagination, an agent-written CSV, a real offline TSFM forecast and a customer-written checksum receipt. Every MCP container also exchanges a file with the agent in both directions. The customer server is a minimal regression fixture with its own image and entrypoint, not a claim of compatibility with every customer deployment. No benchmark tasks or fixture datasets are bundled.

This checks agent Python cannot connect by database hostname or known IP, has no database environment credentials or Docker socket, and can still perform real MCP reads/writes and exchange files both ways. It independently checks the persisted record and removes its containers/volumes. CI runs this gate. Arbitrary customer Compose files are not automatically secured: preserve this boundary and rerun the check for any deployment changes. Inference or external customer endpoints need a scoped Harbor allowlist/proxy; do not give the agent host networking or backend access. The older `src/couchdb/docker-compose.yaml` is a standalone developer database launcher, not this isolated task topology.

## Share files

CouchDB sharing does **not** share container filesystems. Mount the same trial-local volume at `/workspace-share` in the agent and participating servers. Use `/workspace-share/inputs` for inputs and `/workspace-share/results` for outputs; configure `TSFM_WORKDIR` and `TSFM_DATA_ROOTS`, permissions and artifact collection accordingly. Remote services need explicit file transfer.

Combine required IoT history pages before materializing a CSV. Check row counts/checksums and read actual result files. A `file://` pointer alone transfers no bytes. Persist records and collect outputs needed by verification; reacquire in-process vibration handles after restart. For custom deliverables and large-response spill, see the [optional Stirrup adapter](../agents/stirrup_agent/README.md).

## Run a task

```sh
.venv-harbor/bin/harbor run -p /path/to/task -a oracle --jobs-dir /path/to/jobs
```

The task supplies its instruction, environment, data/resources, reference solution and independent verifier. Use Harbor agents or the [native Stirrup adapter](../agents/stirrup_agent/README.md); the latter needs its separate image/dependencies.

## Task verification

A reference solution should pass; missing output/no-op should fail. Verify requested values and scope independently. For writes, inspect persisted fields/state; for file handoff, inspect bytes and downstream consumption. Tool calls, finish text and path strings do not establish success. Keep expected answers outside the agent environment. Direct answers belong in `finish.answer`; `finish.reason` is operational metadata.

Check both MCP protocol and domain errors. Separate infrastructure/configuration failures from valid executions that fail task criteria. Output paths, tolerances and accepted alternatives belong to the task, not a global score. No new benchmark or scoring policy is released here.

## Verify the runtime

```sh
uv run pytest src/servers/wo/tests src/servers/iot/tests src/servers/utilities/tests src/servers/fmsr/tests src/servers/vibration/tests src/couchdb/tests -q -k 'not integration'

docker build -f runtime/tsfm/Dockerfile.tests -t assetopsbench/runtime:scientific-tests runtime/tsfm
docker run --rm --network none -v "$PWD:/work" -w /work -e PYTHONPATH=/work/src:/work assetopsbench/runtime:scientific-tests pytest src/servers/tsfm/tests tests -q -k 'not integration'
```

The scientific test image needs the scientific base built above. Adapter tests are in its [guide](../agents/stirrup_agent/README.md); maintained gates are in [CI](../.github/workflows/harbor-runtime.yml). Tests do not establish real-model performance or compatibility with every resource/deployment.

[Documentation index](README.md) · [Project overview](../README.md) · [Contributing](../CONTRIBUTING.md)
