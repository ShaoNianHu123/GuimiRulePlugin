#!/usr/bin/env python3
"""Compute the release matrix for tag pushes or workflow_dispatch."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.common import PLATFORMS, PLATFORM_ORDER, ROOT, platform_version, release_title, tag_name


def parse_bool(value) -> bool:
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in {"1", "true", "yes", "y", "on"}:
        return True
    if text in {"0", "false", "no", "n", "off", ""}:
        return False
    raise ValueError(f"not a boolean: {value!r}")


def select_platforms(value: str) -> list[str]:
    if value == "all":
        return list(PLATFORM_ORDER)
    if value in PLATFORMS:
        return [value]
    raise ValueError(f"platforms must be one of all, {', '.join(PLATFORM_ORDER)}")


def compute_plan(
    event: str,
    ref: str,
    sha: str,
    versions: dict[str, str],
    platforms: str = "all",
    dry_run: bool = False,
) -> dict:
    """Pure release plan. Tag push is always a real publish; dispatch respects dry_run."""
    if event == "push":
        prefix = "refs/tags/"
        if not ref.startswith(prefix):
            raise ValueError("push events can publish only platform tags, not branches")
        tag = ref[len(prefix):]
        selected = None
        for platform in PLATFORM_ORDER:
            if tag.startswith(PLATFORMS[platform]["tag_prefix"]):
                selected = platform
                break
        if selected is None:
            raise ValueError(f"unknown platform tag: {tag}")
        expected = tag_name(selected, versions[selected])
        if tag != expected:
            raise ValueError(f"tag {tag} does not match VERSION-derived tag {expected}")
        selected_platforms = [selected]
        publish = True
    elif event == "workflow_dispatch":
        selected_platforms = select_platforms(platforms)
        publish = not parse_bool(dry_run)
    else:
        raise ValueError(f"unsupported event: {event}")

    matrix = {"include": []}
    for platform in selected_platforms:
        version = versions[platform]
        matrix["include"].append(
            {
                "platform": platform,
                "version": version,
                "tag": tag_name(platform, version),
                "title": release_title(platform, version),
            }
        )
    return {"publish": publish, "matrix": matrix, "sha": sha}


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
    parser.add_argument("--platforms", default="all")
    parser.add_argument("--dry-run", default="false")
    args = parser.parse_args()

    versions = {platform: platform_version(platform) for platform in PLATFORM_ORDER}
    try:
        plan = compute_plan(
            args.event,
            args.ref,
            args.sha,
            versions,
            platforms=args.platforms,
            dry_run=parse_bool(args.dry_run),
        )
    except ValueError as exc:
        print(f"release plan error: {exc}", file=sys.stderr)
        return 2

    for item in plan["matrix"]["include"]:
        existing = tag_commit(item["tag"])
        if existing and existing != args.sha:
            print(
                f"release plan error: {item['tag']} already points to {existing}, not {args.sha}",
                file=sys.stderr,
            )
            return 2
        if args.event == "push" and existing != args.sha:
            print(f"release plan error: tag {item['tag']} does not point to {args.sha}", file=sys.stderr)
            return 2
    if plan["publish"] and not on_default_branch_history(args.sha):
        print(
            f"release plan error: {args.sha} is not contained in origin/master or origin/main",
            file=sys.stderr,
        )
        return 2

    matrix_json = json.dumps(plan["matrix"], ensure_ascii=False, separators=(",", ":"))
    output_path = os.environ.get("GITHUB_OUTPUT")
    if output_path:
        with open(output_path, "a", encoding="utf-8", newline="\n") as handle:
            handle.write(f"publish={'true' if plan['publish'] else 'false'}\n")
            handle.write(f"matrix={matrix_json}\n")
    print(json.dumps(plan, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
