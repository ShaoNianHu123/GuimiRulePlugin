#!/usr/bin/env python3
"""Build the Dice! Lua release zip."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.check_versions import validate_platform
from tools.common import (
    DICE_SCRIPT,
    DIST_DIR,
    ROOT,
    bundle_name,
    platform_version,
    write_reproducible_zip,
)


def build(output_dir: Path) -> list[Path]:
    errors = validate_platform("dice")
    if errors:
        raise SystemExit("\n".join(errors))
    version = platform_version("dice")
    script_bytes = (ROOT / "platforms" / "dice" / DICE_SCRIPT).read_bytes()
    output_dir.mkdir(parents=True, exist_ok=True)
    script_path = output_dir / DICE_SCRIPT
    script_path.write_bytes(script_bytes)
    bundle_path = output_dir / bundle_name("dice", version)
    write_reproducible_zip(bundle_path, [(DICE_SCRIPT, script_bytes)])
    return [script_path, bundle_path]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DIST_DIR / "dice")
    args = parser.parse_args()
    for path in build(args.out.resolve()):
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
