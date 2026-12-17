#!/usr/bin/env python3
"""Verify attachment set, manifest and SHA256SUMS.txt in a release directory."""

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
    platform_version,
    release_attachments,
    release_title,
    sha256_file,
    tag_name,
)

_CHECKSUM_LINE = re.compile(r"^([0-9a-f]{64})  ([^/\\]+)$")


def verify_release_bundle(platform: str, directory: Path) -> list[str]:
    errors: list[str] = []
    version = platform_version(platform)
    attachments = release_attachments(platform, version)
    expected = set(attachments) | {MANIFEST_NAME, CHECKSUM_NAME}
    if not directory.is_dir():
        return [f"{directory}: not a directory"]

    actual = {path.name for path in directory.iterdir() if path.is_file()}
    for name in sorted(expected - actual):
        errors.append(f"missing release file: {name}")
    for name in sorted(actual - expected):
        errors.append(f"unexpected file in release directory: {name}")

    manifest_path = directory / MANIFEST_NAME
    manifest = {}
    if manifest_path.is_file():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"{MANIFEST_NAME}: invalid JSON ({exc})")
    if manifest:
        expected_meta = {
            "schema": 1,
            "platform": platform,
            "displayName": PLATFORMS[platform]["display_name"],
            "version": version,
            "tag": tag_name(platform, version),
            "title": release_title(platform, version),
        }
        for key, value in expected_meta.items():
            if manifest.get(key) != value:
                errors.append(f"{MANIFEST_NAME}: {key} {manifest.get(key)!r} != {value!r}")
        if not isinstance(manifest.get("commit"), str) or not manifest.get("commit"):
            errors.append(f"{MANIFEST_NAME}: commit is missing")
        listed = manifest.get("files")
        if not isinstance(listed, list):
            errors.append(f"{MANIFEST_NAME}: files is not a list")
            listed = []
        names = [item.get("name") for item in listed if isinstance(item, dict)]
        if len(names) != len(set(names)):
            errors.append(f"{MANIFEST_NAME}: duplicate file names")
        if set(names) != set(attachments):
            errors.append(f"{MANIFEST_NAME}: file list does not match expected attachments")
        for item in listed:
            if not isinstance(item, dict):
                errors.append(f"{MANIFEST_NAME}: invalid file entry")
                continue
            name = item.get("name")
            if not isinstance(name, str) or name not in expected:
                continue
            path = directory / name
            if not path.is_file():
                continue
            if item.get("size") != path.stat().st_size:
                errors.append(f"{MANIFEST_NAME}: size mismatch for {name}")
            if item.get("sha256") != sha256_file(path):
                errors.append(f"{MANIFEST_NAME}: sha256 mismatch for {name}")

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
        required = set(attachments) | {MANIFEST_NAME}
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
    parser.add_argument("--platform", required=True, choices=list(PLATFORMS))
    parser.add_argument("--dir", type=Path, default=None, help="default: dist/<platform>")
    args = parser.parse_args()
    directory = (args.dir or (DIST_DIR / args.platform)).resolve()
    errors = verify_release_bundle(args.platform, directory)
    if errors:
        print(f"release bundle verification failed for {directory}:", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return 1
    print(f"OK: verified {args.platform} release bundle in {directory}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
