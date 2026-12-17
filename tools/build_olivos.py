#!/usr/bin/env python3
"""Build the OlivOS OPK and the combined OlivOS release zip."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.check_versions import validate_platform
from tools.common import (
    DIST_DIR,
    OLIVOS_OPK,
    OLIVOS_TEMPLATE,
    ROOT,
    bundle_name,
    collect_package_members,
    platform_version,
    write_reproducible_zip,
)


def build(output_dir: Path) -> list[Path]:
    errors = validate_platform("olivos")
    if errors:
        raise SystemExit("\n".join(errors))
    version = platform_version("olivos")
    source_dir = ROOT / "platforms" / "olivos"
    package_members = collect_package_members(source_dir / "GuimiRulePlugin")
    names = {name for name, _ in package_members}
    if "app.json" not in names or "__init__.py" not in names:
        raise SystemExit("OlivOS package is missing app.json or __init__.py")

    output_dir.mkdir(parents=True, exist_ok=True)
    opk_path = output_dir / OLIVOS_OPK
    write_reproducible_zip(opk_path, package_members)

    template_bytes = (source_dir / OLIVOS_TEMPLATE).read_bytes()
    template_path = output_dir / OLIVOS_TEMPLATE
    template_path.write_bytes(template_bytes)

    bundle_path = output_dir / bundle_name("olivos", version)
    write_reproducible_zip(
        bundle_path,
        [
            (OLIVOS_OPK, opk_path.read_bytes()),
            (OLIVOS_TEMPLATE, template_bytes),
        ],
    )
    return [opk_path, template_path, bundle_path]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DIST_DIR / "olivos")
    args = parser.parse_args()
    paths = build(args.out.resolve())
    for path in paths:
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
