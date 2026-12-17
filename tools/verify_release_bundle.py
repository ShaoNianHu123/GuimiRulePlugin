#!/usr/bin/env python3
"""Verify the unified release directory: three bundles, one manifest and one SHA256SUMS.txt."""

from __future__ import annotations

import argparse
import json
import re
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
    platform_version,
    release_tag,
    release_title,
    sha256_file,
    unified_version,
)

_CHECKSUM_LINE = re.compile(r"^([0-9a-f]{64})  ([^/\\]+)$")


def verify_release_bundle(directory: Path, versions: dict[str, str] | None = None) -> list[str]:
    errors: list[str] = []
    if versions is None:
        versions = {platform: platform_version(platform) for platform in PLATFORM_ORDER}
    try:
        version = unified_version(versions)
    except ValueError as exc:
        return [str(exc)]
    bundles = {platform: bundle_name(platform, versions[platform]) for platform in PLATFORM_ORDER}
    expected = set(bundles.values()) | {MANIFEST_NAME, CHECKSUM_NAME}
    if not directory.is_dir():
        return [f"{directory}: not a directory"]

    entries = list(directory.iterdir())
    for entry in entries:
        if not entry.is_file():
            errors.append(f"unexpected non-file entry in release directory: {entry.name}")
    actual = {entry.name for entry in entries if entry.is_file()}
    for name in sorted(expected - actual):
        errors.append(f"missing release file: {name}")
    for name in sorted(actual - expected):
        errors.append(f"unexpected file in release directory: {name}")

    manifest_path = directory / MANIFEST_NAME
    manifest = {}
    if manifest_path.is_file():
        try:
            loaded = json.loads(manifest_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                manifest = loaded
            else:
                errors.append(f"{MANIFEST_NAME}: top-level value is not an object")
        except Exception as exc:
            errors.append(f"{MANIFEST_NAME}: invalid JSON ({exc})")
    if manifest:
        expected_meta = {
            "schema": 2,
            "version": version,
            "tag": release_tag(version),
            "title": release_title(version),
        }
        for key, value in expected_meta.items():
            if manifest.get(key) != value:
                errors.append(f"{MANIFEST_NAME}: {key} {manifest.get(key)!r} != {value!r}")
        if not isinstance(manifest.get("commit"), str) or not manifest.get("commit"):
            errors.append(f"{MANIFEST_NAME}: commit is missing")
        listed = manifest.get("platforms")
        if not isinstance(listed, list):
            errors.append(f"{MANIFEST_NAME}: platforms is not a list")
            listed = []
        if len(listed) != len(PLATFORM_ORDER):
            errors.append(f"{MANIFEST_NAME}: expected {len(PLATFORM_ORDER)} platform entries")
        seen: set[str] = set()
        for item in listed:
            if not isinstance(item, dict):
                errors.append(f"{MANIFEST_NAME}: invalid platform entry")
                continue
            platform = item.get("id")
            if platform not in PLATFORMS:
                errors.append(f"{MANIFEST_NAME}: unknown platform {platform!r}")
                continue
            if platform in seen:
                errors.append(f"{MANIFEST_NAME}: duplicate platform entry {platform!r}")
                continue
            seen.add(platform)
            expected_entry = {
                "displayName": PLATFORMS[platform]["display_name"],
                "version": versions[platform],
                "file": bundles[platform],
            }
            for key, value in expected_entry.items():
                if item.get(key) != value:
                    errors.append(
                        f"{MANIFEST_NAME}: {platform}.{key} {item.get(key)!r} != {value!r}"
                    )
            name = bundles[platform]
            path = directory / name
            if not path.is_file():
                continue
            if item.get("size") != path.stat().st_size:
                errors.append(f"{MANIFEST_NAME}: size mismatch for {name}")
            if item.get("sha256") != sha256_file(path):
                errors.append(f"{MANIFEST_NAME}: sha256 mismatch for {name}")
        listed_ids = [item.get("id") for item in listed if isinstance(item, dict)]
        if listed_ids != list(PLATFORM_ORDER):
            errors.append(f"{MANIFEST_NAME}: platforms must be ordered as {', '.join(PLATFORM_ORDER)}")
        if seen != set(PLATFORM_ORDER):
            errors.append(f"{MANIFEST_NAME}: platform list does not match expected platforms")

    checksum_path = directory / CHECKSUM_NAME
    checksum_entries: dict[str, str] = {}
    if checksum_path.is_file():
        for number, line in enumerate(checksum_path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            match = _CHECKSUM_LINE.fullmatch(line)
            if not match:
                errors.append(f"{CHECKSUM_NAME}:{number}: malformed line")
                continue
            digest, name = match.groups()
            if name in checksum_entries:
                errors.append(f"{CHECKSUM_NAME}:{number}: duplicate entry for {name}")
            checksum_entries[name] = digest
        required = set(bundles.values()) | {MANIFEST_NAME}
        for name in sorted(required - set(checksum_entries)):
            errors.append(f"{CHECKSUM_NAME}: missing entry for {name}")
        for name in sorted(set(checksum_entries) - required):
            errors.append(f"{CHECKSUM_NAME}: unexpected entry for {name}")
        for name, digest in checksum_entries.items():
            if name not in expected or not (directory / name).is_file():
                continue
            if sha256_file(directory / name) != digest:
                errors.append(f"{CHECKSUM_NAME}: hash mismatch for {name}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", type=Path, default=DIST_DIR / "release", help="default: dist/release")
    args = parser.parse_args()
    directory = args.dir.resolve()
    errors = verify_release_bundle(directory)
    if errors:
        print(f"release bundle verification failed for {directory}:", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return 1
    print(f"OK: verified unified release bundle in {directory}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
