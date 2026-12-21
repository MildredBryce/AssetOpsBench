# Optional native Stirrup adapter

This adapter implements Harbor's installed-agent interface. It consumes native task MCP declarations and exports Harbor-compatible history, trajectories and usage. Local shell execution is optional.

Versions: Harbor 0.25.0, Stirrup 0.2.1, LiteLLM 1.94.0, MCP 1.26.0. Dependencies are separate from the mandatory server package.

```sh
uv pip install --python .venv-harbor/bin/python -r runtime/requirements-host.txt -r agents/stirrup_agent/requirements.txt pytest==9.0.2
docker build -t assetopsbench/agent:stirrup agents/stirrup_agent
LITELLM_LOCAL_MODEL_COST_MAP=True .venv-harbor/bin/python -m pytest agents/stirrup_agent -q
```

Build the scientific base image first, as shown in the [Harbor setup guide](../../docs/harbor-runtime.md). Configure your task's main environment to use the agent image, provide a writable `/work`, and choose its output/artifact paths. Run `agents.stirrup_agent.adapter:StirrupAgent` as the Harbor custom agent and configure the model connection, context_window_tokens, shell_timeout_sec and time_budget_sec.

**Keep the default `code_enabled=false` when using model keys or MCP headers.** The agent can call declared tools, preview spilled results and return a direct answer through `finish.answer`.

For tasks that require a shell, set `--ak code_enabled=true` and supply a model base URL for a keyless endpoint or a private gateway that holds the credentials outside the task container. The client sends `unused` as a placeholder key. The adapter rejects model keys, MCP headers and agent `extra_env` entries other than `LITELLM_BASE_URL` in this mode. Use plain service URLs without embedded credentials or query strings. Keep secrets out of the task image, environment and mounts. Generated commands share the runner's OS user and can read its files and environment.

MCP responses above 100 KiB are saved losslessly under `/workspace-share/mcp_results` by default. The model receives a compact path/checksum handle. Provide writable storage, shared mounts where needed and Harbor artifact collection, or configure `mcp_artifact_dir`. Failed persistence stops the call rather than returning the full payload inline. `read_mcp_artifact` supplies bounded, integrity-checked previews. Explicit code/preview output still reaches the model; this is not a total token-budget guarantee.

Caching is disabled by default. Only explicitly safe reads should be opted in; mutations and unknown operations invalidate snapshots. Remote state needs its own consistency policy.

Temperature is optional; context_summarization_cutoff defaults to 0.75. Final answers and operational reasons are separate; answer_path/answer_format are opt-in task settings. Code workspaces persist under agent logs, while shared outputs use the task's explicit shared directory. No nested Docker backend is used.

This PR contains adapter code and synthetic unit tests, not benchmark tasks, trajectories or model performance results. Attribution and license terms in the project and dependencies continue to apply.

For customer output directories, configure `--ak 'output_roots=["/customer/deliverables"]'`. This replaces the default reported-file roots (`/app/output`, `/workspace-share`, `/work`); retained code-workspace logs remain allowed. Roots must be non-root absolute directories. Reported files must exist and resolve inside a configured root; traversal and escaping symlinks are rejected. `answer_path` remains a separate explicit destination for direct answers. These checks do not replace the task verifier.

## Run with Harbor

From the repository root, use a task whose main environment includes the agent image and required writable paths. Replace the task, model and budget values with your run configuration; supply credentials through Harbor's scoped agent configuration.

```sh
PYTHONPATH="$PWD" .venv-harbor/bin/harbor run \
  -p /path/to/task -a agents.stirrup_agent.adapter:StirrupAgent \
  -m 'provider/model' --ak context_window_tokens=100000 \
  --ak shell_timeout_sec=60 --ak time_budget_sec=180 \
  --jobs-dir /path/to/jobs
```

The task owns network policy, shared mounts, data/resources, output paths and verification. Do not assume another server's local file pointer is readable unless the task explicitly shares or transfers it. See [data exchange](../../docs/harbor-runtime.md#share-files) and [task verification](../../docs/harbor-runtime.md#task-verification). Context/time guidance does not replace Harbor's task timeout configuration.
