#!/usr/bin/env python3
"""Inspect a public Harbor package, optionally run oracle/nop; never invoke a model."""
import argparse
import importlib.metadata
import json
import math
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tomllib

HARBOR_VERSION = "0.25.0"


def inspect_task(task_path, proposal, source_root=None):
    from harbor.models.task.task import Task
    from harbor.models.task.config import TaskConfig
    import yaml

    task_path = Path(task_path).absolute()
    if source_root is not None and not task_path.resolve().is_relative_to(Path(source_root).resolve()):
        raise ValueError("Task path escapes its public source checkout")
    if task_path.is_symlink() or any(p.is_symlink() for p in task_path.rglob("*")):
        raise ValueError("Task packages must not contain symlinks")
    required = ("instruction.md", "task.toml", "README.md", "environment/Dockerfile",
                "solution/solve.sh", "tests/Dockerfile", "tests/test.sh")
    if not all((task_path / name).is_file() for name in required):
        raise ValueError("Missing required task/reference/verifier files")
    if importlib.metadata.version("harbor") != HARBOR_VERSION:
        raise ValueError("Use the runtime-pinned Harbor version")
    raw = tomllib.loads((task_path / "task.toml").read_text())
    if set(raw) - set(TaskConfig.model_fields):
        raise ValueError("Unrecognized top-level task.toml fields")
    if raw.get("schema_version") != "1.4":
        raise ValueError("Explicit schema_version 1.4 is required")
    meta = raw.get("metadata", {})
    if meta.get("access") != "public" or type(meta.get("approval_issue")) is not int or meta["approval_issue"] != proposal:
        raise ValueError("Public access and matching approved-proposal metadata are required")
    for name in ("owner", "task_family", "data_provenance"):
        if not isinstance(meta.get(name), str) or not meta[name].strip():
            raise ValueError("Missing metadata: " + name)
    for name in ("asset_classes", "capabilities"):
        if not isinstance(meta.get(name), list) or not meta[name] or not all(isinstance(x, str) and x.strip() for x in meta[name]):
            raise ValueError("Expected nonempty string list: " + name)
    verifier = raw.get("verifier", {})
    if verifier.get("environment_mode") != "separate":
        raise ValueError("Separate verifier is required")
    if verifier.get("environment", {}).get("network_mode") != "no-network":
        raise ValueError("Verifier must explicitly disable its network")
    artifacts = raw.get("artifacts", [])
    if not artifacts:
        raise ValueError("Declare verification artifacts at top level")
    for entry in artifacts:
        source = entry if isinstance(entry, str) else entry.get("source", "")
        parts = PurePosixPath(source).parts
        if (not source.startswith("/") or ".." in parts or source in {"/", "/app", "/workspace", "/root"} or
                any(p in {"tests", "solution", ".ssh", ".aws", ".git"} for p in parts)):
            raise ValueError("Artifact scope is unsafe or too broad")
    for label, config in [("agent", raw.get("environment", {})), ("verifier", verifier.get("environment", {}))]:
        for key, maximum in [("cpus", 4), ("memory_mb", 16384)]:
            value = config.get(key)
            if type(value) not in (int, float) or not math.isfinite(value) or not 0 < value <= maximum:
                raise ValueError(f"{label}: explicit bounded {key} required")
        build_timeout = config.get("build_timeout_sec", 600)
        if type(build_timeout) not in (int, float) or not math.isfinite(build_timeout) or not 0 < build_timeout <= 1200:
            raise ValueError(f"{label}: build timeout exceeds validation lane")
        if config.get("gpus", 0) or config.get("tpu"):
            raise ValueError("GPU/TPU tasks need a separately approved validation lane")
    for label, config in [("agent", raw.get("agent", {})), ("verifier", verifier)]:
        value = config.get("timeout_sec")
        if type(value) not in (int, float) or not math.isfinite(value) or not 0 < value <= 1800:
            raise ValueError(f"{label}: explicit timeout at most 1800 seconds required")
    build_timeout = raw.get("environment", {}).get("build_timeout_sec")
    if type(build_timeout) not in (int, float) or not math.isfinite(build_timeout) or not 0 < build_timeout <= 1200:
        raise ValueError("Explicit build timeout at most 1200 seconds required")
    forbidden = re.compile(r"(^|[_.-])(answer[_.-]?key|ground[_.-]?truth|oracle|solution|judge|corrections)([_.-]|$)", re.I)
    for file in (task_path / "environment").rglob("*"):
        if any(part in {"tests", "solution", ".git", ".ssh", ".aws"} for part in file.relative_to(task_path).parts) or forbidden.search(file.name):
            raise ValueError("Possible reference/credential material in the agent context")
    for file in (task_path / "environment").glob("*compose*.y*ml"):
        compose = yaml.safe_load(file.read_text()) or {}
        if compose.get("include") or compose.get("secrets") or compose.get("configs"):
            raise ValueError("Compose imports and host-sourced configs need specialist review")
        for network in compose.get("networks", {}).values():
            if isinstance(network, dict) and (network.get("external") or network.get("driver") == "host"):
                raise ValueError("External/host networks are not allowed")
        for service in compose.get("services", {}).values():
            if service.get("extends") or service.get("secrets") or service.get("configs") or service.get("security_opt"):
                raise ValueError("Compose imports and security overrides need specialist review")
            build = service.get("build")
            if build:
                context = build if isinstance(build, str) else build.get("context", ".")
                context_path = (file.parent / context).resolve()
                if not context_path.is_relative_to(task_path.resolve()) or not context_path.is_dir():
                    raise ValueError("Compose build context escapes the task or is unavailable")
                if isinstance(build, dict):
                    if any(build.get(k) for k in ("additional_contexts", "secrets", "ssh", "privileged", "entitlements")):
                        raise ValueError("Compose build privileges/host inputs need specialist review")
                    dockerfile = build.get("dockerfile", "Dockerfile")
                    if not (context_path / dockerfile).resolve().is_relative_to(task_path.resolve()):
                        raise ValueError("Compose Dockerfile escapes the task")
            if any(service.get(k) for k in ("privileged", "devices", "cap_add", "pid", "ipc", "userns_mode", "volumes_from", "env_file")):
                raise ValueError("Compose isolation settings require specialist review")
            if service.get("network_mode") == "host" or service.get("ports"):
                raise ValueError("Host networking/port publication is not allowed in this lane")
            for mount in service.get("volumes", []):
                # Named task-owned volumes and anonymous container paths are supported; host binds are not.
                if isinstance(mount, dict):
                    if mount.get("type") != "volume":
                        raise ValueError("Host mounts are not allowed in this lane")
                elif ":" in mount and not re.fullmatch(r"[A-Za-z0-9_-]+", mount.split(":", 1)[0]):
                    raise ValueError("Host mounts are not allowed in this lane")
        if any(v.get("external") for v in compose.get("volumes", {}).values() if isinstance(v, dict)):
            raise ValueError("External shared volumes are not allowed")
    # Native loader validates config, artifacts and input/test paths. No task script is executed here.
    Task(task_path)
    return {"schema": "aob.scenario-validation.v1", "static": "passed", "proposal": proposal,
            "harbor_version": HARBOR_VERSION, "execution": "not-run"}


def summarize_trials(job_dir, expected_count, expected_reward):
    trials = []
    for file in Path(job_dir).rglob("result.json"):
        result = json.loads(file.read_text())
        if "trial_name" not in result:
            continue
        if result.get("exception_info") is not None or not result.get("finished_at"):
            raise ValueError("Infrastructure failure or unfinished trial; not a task failure")
        verifier_result = result.get("verifier_result")
        rewards = verifier_result.get("rewards") if isinstance(verifier_result, dict) else None
        reward = rewards.get("reward") if isinstance(rewards, dict) else None
        if type(reward) not in (int, float) or not math.isfinite(reward) or reward != expected_reward:
            raise ValueError("Missing, invalid or unexpected native reward")
        trials.append(reward)
    if len(trials) != expected_count:
        raise ValueError("Expected trial count not observed")
    return {"trials": len(trials), "expected_reward": expected_reward, "passed": True}


def execute(task_path, proposal, jobs_dir, attempts=3, source_root=None):
    report = inspect_task(task_path, proposal, source_root)
    jobs_dir = Path(jobs_dir).absolute()
    jobs_dir.mkdir(parents=True, exist_ok=False)
    for agent, count, reward in [("oracle", attempts, 1), ("nop", 1, 0)]:
        command = [str(Path(sys.executable).parent / "harbor"), "run",
                   "-p", str(Path(task_path).absolute()), "--agent", agent,
                   "--n-attempts", str(count), "--n-concurrent", "1",
                   "--jobs-dir", str(jobs_dir / agent)]
        with (jobs_dir / (agent + ".log")).open("w") as log:
            subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=10000)
        report[agent] = summarize_trials(jobs_dir / agent, count, reward)
    report["execution"] = "passed"
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", type=Path)
    parser.add_argument("--proposal", type=int, required=True)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--source-root", type=Path)
    parser.add_argument("--jobs-dir", type=Path)
    parser.add_argument("--summary", type=Path)
    args = parser.parse_args()
    try:
        if args.execute and args.jobs_dir is None:
            raise ValueError("--jobs-dir is required for execution and must not already exist")
        result = execute(args.task, args.proposal, args.jobs_dir, source_root=args.source_root) if args.execute else inspect_task(args.task, args.proposal, args.source_root)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        result = {"schema": "aob.scenario-validation.v1", "status": "failed",
                  "error_type": type(error).__name__, "detail": str(error)}
        if args.summary:
            args.summary.parent.mkdir(parents=True, exist_ok=True)
            args.summary.write_text(json.dumps(result, indent=2) + "\n")
        print(json.dumps(result))
        raise SystemExit(1)
    if args.summary:
        args.summary.parent.mkdir(parents=True, exist_ok=True)
        args.summary.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))
