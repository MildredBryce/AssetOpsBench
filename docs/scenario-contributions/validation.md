# Harbor validation pipeline

Two workflows are proposed on this branch:

- **Scenario contribution checks** runs the infrastructure's synthetic unit tests and TOML parsing on ordinary PRs with a read-only token and no repository secrets. It does not fetch or execute contributed task packages.
- **Harbor scenario validation** is manual only. A maintainer inspects and approves a public task commit, then supplies its repository, full SHA, `tasks/<family>/<name>` path and an open proposal issue labeled `proposal-approved` in this repository.

The manual workflow confirms through GitHub's unauthenticated public API that the task repository is public and the commit/proposal exist. It checks out that exact SHA without persisted credentials, enforces source-path containment, uses the immutable default-branch dispatch commit's validation code, installs the pinned Harbor CLI, runs static/schema checks, then runs oracle three times and no-op once through native Harbor/Docker. Only native `<job>/<trial>/result.json` files are read; result-like files inside agent artifacts are ignored. Every expected trial must have matching task name/checksum and agent, separate-verifier mode, coherent completed timestamps, no infrastructure exception, and a binary `reward`: oracle 1, no-op 0. Task files are rehashed after each arm. The report retains the native task checksum, validator source hash and hashes of the consumed trial results. CLI exit status alone is insufficient. Correctly recorded rewards that violate the oracle/no-op controls produce `control-failed`, with both arms reported; malformed/missing results or execution exceptions are infrastructure failures, not agent performance scores.

Only the sanitized summary is uploaded. Task programs are arbitrary code: use GitHub-hosted ephemeral runners, never self-hosted machines carrying data or credentials. No provider secrets, write token, model trials, `pull_request_target`, privileged publishing job or automatic acceptance are configured. Manual dispatch is the maintainer's authorization to execute the pinned public task code. A source saying `access = "public"` is not enough: repository visibility and human license review both matter.

## Local use

```sh
python3.12 -m venv /tmp/aob-scenario-review-env
/tmp/aob-scenario-review-env/bin/pip install -r runtime/requirements-host.txt PyYAML==6.0.2
/tmp/aob-scenario-review-env/bin/python scripts/scenario_review/validate.py /path/to/public/task --proposal 123
/tmp/aob-scenario-review-env/bin/python scripts/scenario_review/validate.py /path/to/public/task --proposal 123 --execute --jobs-dir /tmp/aob-scenario-jobs
```

`--execute` runs only native `oracle` and `nop`; it does not select a model. Review untrusted packages first. Never execute a contributed task on a workstation carrying production credentials or restricted data merely because static checks passed.

The checker reads the native schema, checks source paths, required metadata, separate-verifier mode, declared artifacts and bounded CPU-only resources. It flags obvious grading-file leaks and risky Compose settings, out-of-task build contexts, imports and external networks. These checks are not a sandbox or a complete secret/leakage proof. The reviewer must inspect build steps, services, network access, code execution and runtime behavior.

Dispatches are allowed from the default branch only, and action implementations are pinned to immutable commits. Both execution arms share an 80-minute wall budget inside the 90-minute job; a timeout blocks validation and does not establish a task failure.

The standard CPU lane allows up to 4 CPUs / 16 GiB per declared environment, explicit timeouts up to 1800 seconds per agent/verifier phase and builds up to 1200 seconds. These are review-lane budgets, not universal task-quality requirements. GPU, larger or longer tasks need a separately approved execution environment; this workflow rejects them rather than silently upgrading resources. Native Harbor schema 1.4 uses `network_mode = "no-network"` for an offline verifier in the pinned version.

For an infrastructure-only smoke check, generate a disposable arithmetic task outside the checkout:

```sh
python3 scripts/scenario_review/make_smoke_task.py /tmp/aob-synthetic-smoke
/tmp/aob-scenario-review-env/bin/python scripts/scenario_review/validate.py /tmp/aob-synthetic-smoke --proposal 1 --execute --jobs-dir /tmp/aob-smoke-jobs
```

This is synthetic plumbing evidence, not an industrial benchmark task or a model evaluation. It generates all task files at the destination; nothing is committed under `tasks/`.

## Reviewer and model evaluation

When judge execution is explicitly authorized and configured, use `harbor check /path/to/task -r docs/scenario-contributions/implementation-rubric.toml -m <judge-model>` with the pinned CLI. Harbor 0.25 accepts only `pass`, `fail` and `not_applicable` for rubric outcomes. The rubric uses `fail` plus explanation prefix `EVIDENCE_MISSING` for absent evidence; the human review retains that as `unknown` rather than a demonstrated defect. No judge call is part of these workflows. The [reviewer skill](../../.agents/skills/review-harbor-scenario/SKILL.md) requires commit-matched evidence, positive/negative controls and artifact/state inspection before accepting a scenario. Paid trials, adversarial trials and any publication require their own authorization.
