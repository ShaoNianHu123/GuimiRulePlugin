#!/usr/bin/env python3
"""Build the SealDice JavaScript release zip."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.check_versions import validate_platform
from tools.common import (
    DIST_DIR,
    ROOT,
    SEALDICE_SCRIPT,
    bundle_name,
    platform_version,
    write_reproducible_zip,
)


def build(output_dir: Path) -> list[Path]:
    errors = validate_platform("sealdice")
    if errors:
        raise SystemExit("\n".join(errors))
    version = platform_version("sealdice")
    script_bytes = (ROOT / "platforms" / "sealdice" / SEALDICE_SCRIPT).read_bytes()
    output_dir.mkdir(parents=True, exist_ok=True)
    script_path = output_dir / SEALDICE_SCRIPT
    script_path.write_bytes(script_bytes)
    bundle_path = output_dir / bundle_name("sealdice", version)
    write_reproducible_zip(bundle_path, [(SEALDICE_SCRIPT, script_bytes)])
    return [script_path, bundle_path]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DIST_DIR / "sealdice")
    args = parser.parse_args()
    for path in build(args.out.resolve()):
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
