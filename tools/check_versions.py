#!/usr/bin/env python3
"""Check VERSION files, in-plugin version metadata, changelogs and release links."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.common import PLATFORMS, PLATFORM_ORDER, ROOT, read_text, release_tag, unified_version

SEMVER_RE = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$")


def _version_core(version: str) -> tuple[int, int, int]:
    match = re.match(r"^(\d+)\.(\d+)\.(\d+)", version)
    if not match:
        raise ValueError(version)
    return tuple(int(part) for part in match.groups())  # type: ignore[return-value]


def _require_contains(errors: list[str], text: str, needle: str, hint: str) -> None:
    if needle not in text:
        errors.append(f"{hint}: missing {needle!r}")


def _require_release_reference(errors: list[str], text: str, tag: str, hint: str) -> None:
    if f"/releases/tag/{tag}" not in text and f"/releases/download/{tag}/" not in text:
        errors.append(f"{hint}: missing release tag or download link for {tag}")


def validate_platform(platform: str, root: Path = ROOT) -> list[str]:
    """Validate one platform and its README/changelog. Returns human-readable errors."""
    meta = PLATFORMS[platform]
    source_dir = root / meta["source_dir"]
    errors: list[str] = []

    version_path = source_dir / "VERSION"
    if not version_path.is_file():
        return [f"{version_path}: missing"]
    version = read_text(version_path).strip()
    if not SEMVER_RE.fullmatch(version):
        errors.append(f"{version_path}: invalid SemVer {version!r}")
        return errors

    tag = release_tag(version)
    changelog = source_dir / "CHANGELOG.md"
    if not changelog.is_file():
        errors.append(f"{changelog}: missing")
    else:
        changelog_text = read_text(changelog)
        if not re.search(rf"^## \[{re.escape(version)}\](?:\s|$)", changelog_text, re.MULTILINE):
            errors.append(f"{changelog}: no section for [{version}]")

    if platform == "olivos":
        app_path = source_dir / "GuimiRulePlugin" / "app.json"
        try:
            app = json.loads(read_text(app_path))
        except Exception as exc:
            errors.append(f"{app_path}: invalid JSON ({exc})")
            app = {}
        if app.get("version") != version:
            errors.append(f"{app_path}: version {app.get('version')!r} != VERSION {version!r}")
        if app.get("namespace") != "GuimiRulePlugin":
            errors.append(f"{app_path}: namespace changed from GuimiRulePlugin")
        if "v" + version not in str(app.get("info", "")):
            errors.append(f"{app_path}: info does not mention v{version}")

        template_path = source_dir / "gm.json"
        try:
            template = json.loads(read_text(template_path))
        except Exception as exc:
            errors.append(f"{template_path}: invalid JSON ({exc})")
            template = {}
        gm = template.get("gm", {}) if isinstance(template, dict) else {}
        if gm.get("version") != version:
            errors.append(f"{template_path}: gm.version {gm.get('version')!r} != VERSION {version!r}")
        require_plugin = gm.get("requirePlugin", {})
        if require_plugin.get("namespace") != "GuimiRulePlugin":
            errors.append(f"{template_path}: requirePlugin.namespace changed from GuimiRulePlugin")
        minimum = str(require_plugin.get("minVersion", ""))
        if not SEMVER_RE.fullmatch(minimum):
            errors.append(f"{template_path}: invalid requirePlugin.minVersion {minimum!r}")
        elif _version_core(minimum) > _version_core(version):
            errors.append(f"{template_path}: requirePlugin.minVersion {minimum} > package version {version}")
    elif platform == "sealdice":
        js_path = source_dir / "guimi_rule.js"
        js = read_text(js_path)
        header = re.search(r"^//\s*@version\s+(\S+)\s*$", js, re.MULTILINE)
        if not header or header.group(1) != version:
            errors.append(f"{js_path}: @version {header.group(1) if header else None!r} != VERSION {version!r}")
        created = re.search(
            r"seal\.ext\.new\(\s*'GuimiRulePlugin'\s*,\s*'[^']*'\s*,\s*'([^']+)'\s*\)",
            js,
        )
        if not created or created.group(1) != version:
            errors.append(
                f"{js_path}: seal.ext.new version {created.group(1) if created else None!r} != VERSION {version!r}"
            )
    elif platform == "dice":
        lua_path = source_dir / "guimi_rule.lua"
        lua = read_text(lua_path)
        header = re.search(
            r"^\s*诡秘之主 D20 规则插件 for Dice!\s+v(\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?)\s*$",
            lua,
            re.MULTILINE,
        )
        if not header or header.group(1) != version:
            errors.append(f"{lua_path}: header version {header.group(1) if header else None!r} != VERSION {version!r}")

    readme = source_dir / "README.md"
    if not readme.is_file():
        errors.append(f"{readme}: missing")
    root_readme = root / "README.md"
    if not root_readme.is_file():
        errors.append(f"{root_readme}: missing")
    else:
        _require_release_reference(
            errors,
            read_text(root_readme),
            tag,
            f"{root_readme}: current release link for {platform}",
        )
    if readme.is_file():
        _require_release_reference(
            errors,
            read_text(readme),
            tag,
            f"{readme}: current release link for {platform}",
        )
    return errors


def validate_all(root: Path = ROOT) -> list[str]:
    errors: list[str] = []
    versions: dict[str, str] = {}
    for platform in PLATFORM_ORDER:
        path = root / PLATFORMS[platform]["source_dir"] / "VERSION"
        if path.is_file():
            versions[platform] = read_text(path).strip()
    if len(versions) == len(PLATFORM_ORDER):
        try:
            unified_version(versions)
        except ValueError as exc:
            errors.append(str(exc))
    for platform in PLATFORM_ORDER:
        errors.extend(validate_platform(platform, root=root))
    return errors


def main() -> int:
    errors = validate_all()
    if errors:
        print("version/document validation failed:", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return 1
    versions = {platform: (ROOT / PLATFORMS[platform]["source_dir"] / "VERSION").read_text(encoding="utf-8").strip()
                for platform in PLATFORM_ORDER}
    print("OK: " + ", ".join(f"{platform}={version}" for platform, version in versions.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
