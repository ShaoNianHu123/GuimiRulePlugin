"""Paths, platform metadata and deterministic packaging helpers shared by tools."""

from __future__ import annotations

import hashlib
import os
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST_DIR = ROOT / "dist"

MANIFEST_NAME = "release-manifest.json"
CHECKSUM_NAME = "SHA256SUMS.txt"

PLATFORMS = {
    "olivos": {
        "display_name": "OlivOS/Python",
        "source_dir": "platforms/olivos",
        "bundle_stem": "olivos.guimiruleplugin",
    },
    "sealdice": {
        "display_name": "SealDice/JS",
        "source_dir": "platforms/sealdice",
        "bundle_stem": "sealdice.guimiruleplugin",
    },
    "dice": {
        "display_name": "Dice!/Lua",
        "source_dir": "platforms/dice",
        "bundle_stem": "dice.guimiruleplugin",
    },
}

PLATFORM_ORDER = ("olivos", "sealdice", "dice")

# 文件名仍用历史命名里的 LU 大写写法；外层 zip 使用统一的 ASCII 小写平台前缀。
OLIVOS_OPK = "GuimiRulePlugin.opk"
OLIVOS_TEMPLATE = "gm.json"
SEALDICE_SCRIPT = "guimi_rule.js"
DICE_SCRIPT = "guimi_rule.lua"

_EXCLUDED_PACKAGE_PARTS = {"__pycache__"}
_EXCLUDED_PACKAGE_SUFFIXES = {".pyc", ".pyo", ".opk", ".zip", ".bak", ".orig"}


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    """Write UTF-8 with LF endings so output is stable on Windows and Linux."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def platform_version(platform: str) -> str:
    return read_text(ROOT / PLATFORMS[platform]["source_dir"] / "VERSION").strip()


def bundle_name(platform: str, version: str) -> str:
    return f"{PLATFORMS[platform]['bundle_stem']}{version}.zip"


def unified_version(versions: dict[str, str] | None = None) -> str:
    """Return the one version shared by all platforms, or reject a mixed-version tree."""
    if versions is None:
        versions = {platform: platform_version(platform) for platform in PLATFORM_ORDER}
    unique = set(versions.values())
    if len(unique) != 1:
        details = ", ".join(f"{platform}={versions.get(platform)}" for platform in PLATFORM_ORDER)
        raise ValueError(f"platform versions must match for a unified release: {details}")
    return next(iter(unique))


def release_tag(version: str) -> str:
    return f"v{version}"


def release_title(version: str) -> str:
    return f"诡秘之主 D20 跑团规则插件 v{version}"


def release_attachments() -> list[str]:
    """The three platform bundles published in the single unified release, in display order."""
    version = unified_version()
    return [bundle_name(platform, version) for platform in PLATFORM_ORDER]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def detect_commit() -> str:
    env_sha = os.environ.get("GITHUB_SHA")
    if env_sha:
        return env_sha
    try:
        result = subprocess.run(
            ["git", "-C", str(ROOT), "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        )
        return result.stdout.strip()
    except Exception:
        return "unknown"


def collect_package_members(package_dir: Path) -> list[tuple[str, bytes]]:
    """Collect runtime files for the OPK; caches and editor/archive junk stay out."""
    members: list[tuple[str, bytes]] = []
    for path in sorted(package_dir.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(package_dir)
        if any(part in _EXCLUDED_PACKAGE_PARTS or part.startswith(".") for part in rel.parts):
            continue
        if path.suffix.lower() in _EXCLUDED_PACKAGE_SUFFIXES:
            continue
        members.append((rel.as_posix(), path.read_bytes()))
    return members


def write_reproducible_zip(path: Path, members: list[tuple[str, bytes]]) -> None:
    """Create a ZIP with fixed timestamps/permissions, independent of checkout time."""
    normalized = sorted(members, key=lambda item: item[0])
    seen: set[str] = set()
    for name, _ in normalized:
        if not name or name.startswith("/") or ".." in Path(name).parts:
            raise ValueError(f"unsafe archive member name: {name!r}")
        if name in seen:
            raise ValueError(f"duplicate archive member: {name}")
        seen.add(name)
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, payload in normalized:
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, payload, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
