#!/usr/bin/env python3
"""Assemble the single unified release: three platform bundles, one manifest, one checksum file."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.common import (
    CHECKSUM_NAME,
    DIST_DIR,
    MANIFEST_NAME,
    PLATFORMS,
    PLATFORM_ORDER,
    bundle_name,
    detect_commit,
    platform_version,
    release_tag,
    release_title,
    sha256_file,
    unified_version,
    write_text,
)


def package_release(source_dir: Path, output_dir: Path, commit: str) -> None:
    """Collect ``dist/<platform>/*.zip`` into one clean release directory."""
    source_dir = source_dir.resolve()
    output_dir = output_dir.resolve()
    if output_dir == source_dir or output_dir in source_dir.parents:
        raise SystemExit(f"release output directory {output_dir} must not contain its source directory")
    if not commit.strip():
        raise SystemExit("release commit must not be empty")

    versions = {platform: platform_version(platform) for platform in PLATFORM_ORDER}
    version = unified_version(versions)
    bundles = {platform: bundle_name(platform, versions[platform]) for platform in PLATFORM_ORDER}
    missing = [
        str(source_dir / platform / name)
        for platform, name in bundles.items()
        if not (source_dir / platform / name).is_file()
    ]
    if missing:
        raise SystemExit(f"missing platform bundles for the unified release: {', '.join(missing)}")

    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True)

    platform_entries = []
    for platform in PLATFORM_ORDER:
        name = bundles[platform]
        source = source_dir / platform / name
        destination = output_dir / name
        shutil.copyfile(source, destination)
        platform_entries.append(
            {
                "id": platform,
                "displayName": PLATFORMS[platform]["display_name"],
                "version": versions[platform],
                "file": name,
                "sha256": sha256_file(destination),
                "size": destination.stat().st_size,
            }
        )

    manifest = {
        "schema": 2,
        "version": version,
        "tag": release_tag(version),
        "title": release_title(version),
        "commit": commit,
        "platforms": platform_entries,
    }
    write_text(
        output_dir / MANIFEST_NAME,
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
    )

    checksum_lines = [
        f"{sha256_file(output_dir / name)}  {name}"
        for name in [*bundles.values(), MANIFEST_NAME]
    ]
    write_text(output_dir / CHECKSUM_NAME, "\n".join(checksum_lines) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--src", type=Path, default=DIST_DIR, help="directory containing built <platform>/ folders")
    parser.add_argument("--out", type=Path, default=None, help="default: <src>/release")
    parser.add_argument("--commit", default=None, help="source commit; defaults to GITHUB_SHA or git HEAD")
    args = parser.parse_args()
    source_dir = args.src.resolve()
    output_dir = (args.out or (source_dir / "release")).resolve()
    commit = args.commit or detect_commit()
    package_release(source_dir, output_dir, commit)
    print(f"packaged unified release in {output_dir} (commit {commit})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
