#!/usr/bin/env python3
"""Create release-manifest.json and SHA256SUMS.txt for one built platform."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.common import (
    CHECKSUM_NAME,
    DIST_DIR,
    MANIFEST_NAME,
    PLATFORMS,
    detect_commit,
    platform_version,
    release_attachments,
    release_title,
    sha256_file,
    tag_name,
    write_text,
)


def package_release(platform: str, directory: Path, commit: str) -> None:
    version = platform_version(platform)
    attachments = release_attachments(platform, version)
    missing = [name for name in attachments if not (directory / name).is_file()]
    if missing:
        raise SystemExit(f"missing release attachments in {directory}: {', '.join(missing)}")

    files = []
    for name in attachments:
        path = directory / name
        files.append(
            {
                "name": name,
                "sha256": sha256_file(path),
                "size": path.stat().st_size,
            }
        )
    manifest = {
        "schema": 1,
        "platform": platform,
        "displayName": PLATFORMS[platform]["display_name"],
        "version": version,
        "tag": tag_name(platform, version),
        "title": release_title(platform, version),
        "commit": commit,
        "files": files,
    }
    write_text(
        directory / MANIFEST_NAME,
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
    )

    checksum_lines = [
        f"{sha256_file(directory / name)}  {name}"
        for name in [*attachments, MANIFEST_NAME]
    ]
    write_text(directory / CHECKSUM_NAME, "\n".join(checksum_lines) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--platform", required=True, choices=list(PLATFORMS))
    parser.add_argument("--dir", type=Path, default=None, help="default: dist/<platform>")
    parser.add_argument("--commit", default=None, help="source commit; defaults to GITHUB_SHA or git HEAD")
    args = parser.parse_args()
    directory = (args.dir or (DIST_DIR / args.platform)).resolve()
    commit = args.commit or detect_commit()
    package_release(args.platform, directory, commit)
    print(f"packaged {args.platform} in {directory} (commit {commit})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
