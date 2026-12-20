# Task-owned verification

Harbor invokes the task verifier; AssetOpsBench supplies industrial tools and runtime support. The legacy evaluator, scorer registry and runner CLI are removed. This change introduces no benchmark tasks, global scoring thresholds or replacement score for a published benchmark.

## Define the contract in the task

Use the native task instruction, environment and verifier to declare the requested outcome, permissible data/resources, output paths and acceptance conditions. A reference solution should pass; a no-op/missing-output control should fail. Keep expected answers and verifier-only resources out of the agent environment. Agent choice must not silently change the task or its correctness criteria.

For read/analysis tasks, check the requested scope, selected records, calculations and output format against independently obtained evidence. For writes, inspect the persisted target record, changed fields and required state transition; a tool call, status message or finish reason is insufficient. For file exchange, check the actual bytes/rows/schema and downstream consumption rather than trusting a path string. Numerical tolerances and admissible alternatives belong in the task contract, not an undocumented global rule.

## Report outcomes and errors separately

Check both MCP protocol errors and domain `error` payloads. Invalid configuration, unavailable resources or verifier crashes must remain distinguishable from a valid execution that fails the task. Capture partial artifacts and original errors; do not convert infrastructure failures into invented capability scores.

Collect outputs, relevant sidecar evidence and native logs/trajectories as configured by the task. The optional adapter exports usage, with unknown cost left unknown. A direct answer belongs in `finish.answer`; `finish.reason` is operational metadata. File-producing tasks may report existing deliverables under configured output roots. The task verifier still decides correctness.

## Scope of validation

The runtime has regression, packaging and MCP integration checks. These are functional correctness checks, not real-model benchmark results or evidence that historical scores transfer. Published tutorials and studies retain their own data/scoring contracts; follow their pinned release when reproducing them. Public design guidelines are research references, not executable current-main evaluator settings.

See [Harbor setup](harbor-runtime.md), [data exchange](data.md) and [MCP tools](mcp-servers.md). The [CI workflow](../.github/workflows/harbor-runtime.yml) records maintained runtime checks.
