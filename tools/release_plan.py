#!/usr/bin/env python3
"""Compute the single unified release plan for version-tag pushes or workflow_dispatch."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.common import (
    PLATFORM_ORDER,
    ROOT,
    platform_version,
    release_tag,
    release_title,
    unified_version,
)


def parse_bool(value) -> bool:
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in {"1", "true", "yes", "y", "on"}:
        return True
    if text in {"0", "false", "no", "n", "off", ""}:
        return False
    raise ValueError(f"not a boolean: {value!r}")


def compute_plan(
    event: str,
    ref: str,
    sha: str,
    versions: dict[str, str],
    dry_run: bool = False,
) -> dict:
    """Pure release plan. All platforms share one version and one tag; dispatch respects dry_run."""
    version = unified_version(versions)
    tag = release_tag(version)
    title = release_title(version)
    if event == "push":
        prefix = "refs/tags/"
        if not ref.startswith(prefix):
            raise ValueError("push events can publish only version tags, not branches")
        pushed_tag = ref[len(prefix):]
        if pushed_tag != tag:
            raise ValueError(f"tag {pushed_tag} does not match VERSION-derived tag {tag}")
        publish = True
    elif event == "workflow_dispatch":
        publish = not parse_bool(dry_run)
    else:
        raise ValueError(f"unsupported event: {event}")
    return {"publish": publish, "version": version, "tag": tag, "title": title, "sha": sha}


def _git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(ROOT), *args],
        check=False,
        capture_output=True,
        text=True,
    )


def tag_commit(tag: str) -> str | None:
    result = _git("rev-parse", "--verify", "--quiet", f"refs/tags/{tag}^{{commit}}")
    return result.stdout.strip() if result.returncode == 0 else None


def on_default_branch_history(sha: str) -> bool:
    result = _git("branch", "-r", "--contains", sha)
    branches = {line.strip() for line in result.stdout.splitlines() if line.strip()}
    return bool({"origin/master", "origin/main"} & branches)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--event", required=True)
    parser.add_argument("--ref", required=True)
    parser.add_argument("--sha", required=True)
    parser.add_argument("--dry-run", default="false")
    args = parser.parse_args()

    versions = {platform: platform_version(platform) for platform in PLATFORM_ORDER}
    try:
        plan = compute_plan(
            args.event,
            args.ref,
            args.sha,
            versions,
            dry_run=parse_bool(args.dry_run),
        )
    except ValueError as exc:
        print(f"release plan error: {exc}", file=sys.stderr)
        return 2

    existing = tag_commit(plan["tag"])
    if existing and existing != args.sha:
        print(
            f"release plan error: {plan['tag']} already points to {existing}, not {args.sha}",
            file=sys.stderr,
        )
        return 2
    if args.event == "push" and existing != args.sha:
        print(f"release plan error: tag {plan['tag']} does not point to {args.sha}", file=sys.stderr)
        return 2
    if plan["publish"] and not on_default_branch_history(args.sha):
        print(
            f"release plan error: {args.sha} is not contained in origin/master or origin/main",
            file=sys.stderr,
        )
        return 2

    output_path = os.environ.get("GITHUB_OUTPUT")
    if output_path:
        with open(output_path, "a", encoding="utf-8", newline="\n") as handle:
            handle.write(f"publish={'true' if plan['publish'] else 'false'}\n")
            handle.write(f"version={plan['version']}\n")
            handle.write(f"tag={plan['tag']}\n")
            handle.write(f"title={plan['title']}\n")
    print(json.dumps(plan, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
