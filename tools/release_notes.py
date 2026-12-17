#!/usr/bin/env python3
"""Render release notes from a platform CHANGELOG section plus install steps."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.common import (
    PLATFORMS,
    ROOT,
    bundle_name,
    platform_version,
    read_text,
    release_title,
    tag_name,
)

INSTALL_STEPS = {
    "olivos": (
        "1. 下载附件 `{bundle}`（内含 `GuimiRulePlugin.opk` 与 `gm.json`），或分别下载两个独立文件。\n"
        "2. 将 `GuimiRulePlugin.opk` 放入 OlivOS 的 `plugin/` 目录。\n"
        "3. 将 `gm.json` 放入 OlivaDiceCore 的人物卡模板目录（`unity/extend/template/`，以实际 ODC 配置为准）。\n"
        "4. 确认已安装并启用 [OlivaDiceCore](https://github.com/OlivOS-Team/OlivaDiceCore)，随后重启或重载 OlivOS。\n"
        "5. 在群内用 `.st rule gm`、`.st temp gm` 等切换人物卡模板/规则后再使用 `.gm`。\n"
        "详细说明见仓库 `platforms/olivos/README.md`。"
    ),
    "sealdice": (
        "1. 下载附件 `{bundle}`，解压得到 `guimi_rule.js`（也可直接下载独立脚本）。\n"
        "2. 将 `guimi_rule.js` 放入 SealDice 的 `data/plugin/` 目录。\n"
        "3. 重启 SealDice，或在 WebUI 中重载 JavaScript 插件。\n"
        "4. 在群内使用 `.ext GuimiRulePlugin on` 开启扩展。\n"
        "详细说明见仓库 `platforms/sealdice/README.md`。"
    ),
    "dice": (
        "1. 下载附件 `{bundle}`，解压得到 `guimi_rule.lua`（也可直接下载独立脚本）。\n"
        "2. 将 `guimi_rule.lua` 放入 Dice! 的 `plugin/` 目录。\n"
        "3. 重启 Dice! 即可加载；角色数据继续使用 Dice! 原生的 `.pc` / `.st` 管理。\n"
        "详细说明见仓库 `platforms/dice/README.md`。"
    ),
}


def extract_changelog_section(platform: str, version: str) -> str:
    path = ROOT / PLATFORMS[platform]["source_dir"] / "CHANGELOG.md"
    text = read_text(path)
    match = re.search(
        rf"^## \[{re.escape(version)}\][^\n]*\n(?P<body>.*?)(?=^## |\Z)",
        text,
        flags=re.MULTILINE | re.DOTALL,
    )
    if not match or not match.group("body").strip():
        raise ValueError(f"{path}: no changelog body for [{version}]")
    return match.group("body").strip()


def build_release_notes(platform: str, version: str) -> str:
    body = extract_changelog_section(platform, version)
    install = INSTALL_STEPS[platform].format(bundle=bundle_name(platform, version))
    return (
        f"# {release_title(platform, version)}\n\n"
        f"标签：`{tag_name(platform, version)}`\n\n"
        "### 安装\n\n"
        f"{install}\n\n"
        "### 本版本变更\n\n"
        f"{body}\n\n"
        "### 附件与校验\n\n"
        "- 请下载本 Release 的附件；GitHub 自动附带的 `Source code (zip/tar.gz)` 是源码归档，**不是安装包**。\n"
        "- `SHA256SUMS.txt` 提供每个附件（含清单）的 SHA-256；`release-manifest.json` 记录平台、版本、源码提交和附件哈希。\n"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--platform", required=True, choices=list(PLATFORMS))
    parser.add_argument("--version", default=None, help="default: the platform VERSION file")
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()
    version = args.version or platform_version(args.platform)
    notes = build_release_notes(args.platform, version)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(notes, encoding="utf-8", newline="\n")
        print(args.out.resolve())
    else:
        print(notes, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
