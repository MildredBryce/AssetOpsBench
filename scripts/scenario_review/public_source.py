#!/usr/bin/env python3
"""Check public source/proposal identity before a separate checkout; execute no task code."""
import argparse
import json
import re
import urllib.request
from pathlib import PurePosixPath


def validate_identity(repository, sha, task_path, proposal_repository, proposal):
    for value in (repository, proposal_repository):
        if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", value):
            raise ValueError("Expected owner/repository")
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise ValueError("Use a full lowercase commit SHA")
    parts = PurePosixPath(task_path).parts
    if (len(parts) != 3 or parts[0] != "tasks" or
            not all(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", p) for p in parts[1:]) or
            str(PurePosixPath(task_path)) != task_path):
        raise ValueError("Expected tasks/<family>/<kebab-case-name>")
    if not isinstance(proposal, int) or isinstance(proposal, bool) or proposal < 1:
        raise ValueError("Proposal must be a positive issue number")


def get_public(path):
    request = urllib.request.Request("https://api.github.com/" + path,
                                     headers={"Accept": "application/vnd.github+json",
                                              "User-Agent": "AssetOpsBench-public-scenario-review"})
    # Deliberately unauthenticated: do not permit a privileged token to reveal a private source.
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def check_source(repository, sha, task_path, proposal_repository, proposal, get=get_public):
    validate_identity(repository, sha, task_path, proposal_repository, proposal)
    info = get("repos/" + repository)
    if info.get("private") is not False or info.get("visibility") != "public":
        raise ValueError("Only public task repositories are eligible")
    commit = get(f"repos/{repository}/commits/{sha}")
    if commit.get("sha") != sha:
        raise ValueError("Source commit mismatch")
    issue = get(f"repos/{proposal_repository}/issues/{proposal}")
    if (issue.get("state") != "open" or "pull_request" in issue or
            "proposal-approved" not in {x["name"] for x in issue.get("labels", [])}):
        raise ValueError("Proposal must be an open, approved issue in the runtime repository")
    return {"repository": repository, "sha": sha, "task_path": task_path,
            "proposal_repository": proposal_repository, "proposal": proposal}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("repository", "sha", "task-path", "proposal-repository"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--proposal", type=int, required=True)
    args = parser.parse_args()
    print(json.dumps(check_source(args.repository, args.sha, args.task_path,
                                  args.proposal_repository, args.proposal)))
