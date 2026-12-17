"""Regression tests for version checks, unified packaging, release plans and notes."""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import build_dice, build_olivos, build_sealdice  # noqa: E402
from tools.check_versions import validate_all, validate_platform  # noqa: E402
from tools.common import (  # noqa: E402
    CHECKSUM_NAME,
    MANIFEST_NAME,
    OLIVOS_OPK,
    PLATFORM_ORDER,
    bundle_name,
    platform_version,
    release_attachments,
    release_tag,
    release_title,
    unified_version,
    write_reproducible_zip,
)
from tools.package_release import package_release  # noqa: E402
from tools.release_notes import build_release_notes, extract_changelog_section  # noqa: E402
from tools.release_plan import compute_plan, parse_bool  # noqa: E402
from tools.verify_release_bundle import verify_release_bundle  # noqa: E402

COMMIT = "0123456789abcdef0123456789abcdef01234567"
TEMP_ROOT = ROOT / ".tmp" / "release-tool-tests"
BUILDERS = {
    "olivos": build_olivos.build,
    "sealdice": build_sealdice.build,
    "dice": build_dice.build,
}


def _temporary_directory() -> tempfile.TemporaryDirectory:
    """Keep test scratch files inside the workspace (Windows sandboxes may block %TEMP%)."""
    TEMP_ROOT.mkdir(parents=True, exist_ok=True)
    return tempfile.TemporaryDirectory(dir=TEMP_ROOT)


def _build_all(directory: Path) -> None:
    for platform in PLATFORM_ORDER:
        BUILDERS[platform](directory / platform)


def _build_and_package(directory: Path) -> Path:
    source = directory / "dist"
    _build_all(source)
    output = source / "release"
    package_release(source, output, COMMIT)
    return output


def _zip_members(path: Path) -> dict[str, bytes]:
    with zipfile.ZipFile(path) as archive:
        members = {}
        for info in archive.infolist():
            members[info.filename] = archive.read(info)
            if info.date_time != (1980, 1, 1, 0, 0, 0):
                raise AssertionError(f"non-deterministic timestamp for {info.filename}: {info.date_time}")
            if (info.external_attr >> 16) & 0o777 != 0o644:
                raise AssertionError(f"non-deterministic mode for {info.filename}: {info.external_attr:#o}")
        return members


class NamingContractTests(unittest.TestCase):
    def test_ascii_asset_and_unified_tag_names(self) -> None:
        self.assertEqual(bundle_name("olivos", "1.2.0"), "olivos.guimiruleplugin1.2.0.zip")
        self.assertEqual(bundle_name("sealdice", "1.2.0"), "sealdice.guimiruleplugin1.2.0.zip")
        self.assertEqual(bundle_name("dice", "1.2.0"), "dice.guimiruleplugin1.2.0.zip")
        self.assertEqual(release_tag("1.2.0"), "v1.2.0")
        self.assertEqual(release_title("1.2.0"), "诡秘之主 D20 跑团规则插件 v1.2.0")
        self.assertEqual(
            release_attachments(),
            [
                "olivos.guimiruleplugin1.2.0.zip",
                "sealdice.guimiruleplugin1.2.0.zip",
                "dice.guimiruleplugin1.2.0.zip",
            ],
        )
        self.assertEqual(unified_version({"olivos": "1.2.0", "sealdice": "1.2.0", "dice": "1.2.0"}), "1.2.0")
        with self.assertRaises(ValueError):
            unified_version({"olivos": "1.2.0", "sealdice": "1.2.0", "dice": "3.4.5"})


class PackagingTests(unittest.TestCase):
    def test_all_platforms_package_into_one_verifiable_reproducible_release(self) -> None:
        with _temporary_directory() as temp_dir:
            temp = Path(temp_dir)
            out = _build_and_package(temp)
            self.assertEqual(verify_release_bundle(out), [])

            expected = set(release_attachments()) | {MANIFEST_NAME, CHECKSUM_NAME}
            self.assertEqual({path.name for path in out.iterdir()}, expected)

            manifest = json.loads((out / MANIFEST_NAME).read_text(encoding="utf-8"))
            self.assertEqual(manifest["schema"], 2)
            self.assertEqual(manifest["commit"], COMMIT)
            self.assertEqual(manifest["version"], unified_version())
            self.assertEqual(manifest["tag"], release_tag(unified_version()))
            self.assertEqual([item["id"] for item in manifest["platforms"]], list(PLATFORM_ORDER))
            for item in manifest["platforms"]:
                self.assertEqual(item["version"], manifest["version"])
                self.assertEqual(item["file"], bundle_name(item["id"], manifest["version"]))
                self.assertTrue((out / item["file"]).is_file())

            first = {path.name: path.read_bytes() for path in out.iterdir()}
            rebuilt = _build_and_package(temp / "again")
            second = {path.name: path.read_bytes() for path in rebuilt.iterdir()}
            self.assertEqual(first, second, "same source and commit must yield byte-identical release files")
            self.assertEqual(verify_release_bundle(rebuilt), [])

    def test_archive_members_match_sources_and_metadata(self) -> None:
        with _temporary_directory() as temp_dir:
            temp = Path(temp_dir)
            olivos = temp / "olivos"
            build_olivos.build(olivos)
            opk_members = _zip_members(olivos / OLIVOS_OPK)
            source_dir = ROOT / "platforms" / "olivos" / "GuimiRulePlugin"
            expected_sources = {
                path.relative_to(source_dir).as_posix(): path.read_bytes()
                for path in source_dir.rglob("*.py")
            }
            expected_sources["app.json"] = (source_dir / "app.json").read_bytes()
            self.assertEqual(opk_members, expected_sources)
            self.assertEqual(list(opk_members), sorted(opk_members))
            self.assertNotIn("README.md", opk_members)
            self.assertFalse(any("__pycache__" in name for name in opk_members))
            bundle_members = _zip_members(olivos / bundle_name("olivos", platform_version("olivos")))
            self.assertEqual(set(bundle_members), {OLIVOS_OPK, "gm.json"})
            self.assertEqual(bundle_members[OLIVOS_OPK], (olivos / OLIVOS_OPK).read_bytes())
            self.assertEqual(bundle_members["gm.json"], (ROOT / "platforms/olivos/gm.json").read_bytes())

            sealdice = temp / "sealdice"
            build_sealdice.build(sealdice)
            sealdice_zip = _zip_members(sealdice / bundle_name("sealdice", platform_version("sealdice")))
            self.assertEqual(set(sealdice_zip), {"guimi_rule.js"})
            self.assertEqual(
                sealdice_zip["guimi_rule.js"],
                (ROOT / "platforms/sealdice/guimi_rule.js").read_bytes(),
            )

            dice = temp / "dice"
            build_dice.build(dice)
            dice_zip = _zip_members(dice / bundle_name("dice", platform_version("dice")))
            self.assertEqual(set(dice_zip), {"guimi_rule.lua"})
            self.assertEqual(
                dice_zip["guimi_rule.lua"],
                (ROOT / "platforms/dice/guimi_rule.lua").read_bytes(),
            )

    def test_verify_detects_tampering_extra_and_missing_files(self) -> None:
        with _temporary_directory() as temp_dir:
            temp = Path(temp_dir)
            out = _build_and_package(temp)
            tampered = temp / "tampered"
            shutil.copytree(out, tampered)
            bundle = bundle_name("sealdice", unified_version())
            script = tampered / bundle
            script.write_bytes(script.read_bytes() + b"tampered")
            errors = verify_release_bundle(tampered)
            self.assertTrue(any(f"sha256 mismatch for {bundle}" in error for error in errors))
            self.assertTrue(any(f"hash mismatch for {bundle}" in error for error in errors))

            (tampered / "extra.txt").write_text("not part of the release", encoding="utf-8")
            errors = verify_release_bundle(tampered)
            self.assertIn("unexpected file in release directory: extra.txt", errors)

            (tampered / CHECKSUM_NAME).unlink()
            errors = verify_release_bundle(tampered)
            self.assertIn(f"missing release file: {CHECKSUM_NAME}", errors)

    def test_verify_rejects_malformed_checksum_lines(self) -> None:
        with _temporary_directory() as temp_dir:
            out = _build_and_package(Path(temp_dir))
            checksum = out / CHECKSUM_NAME
            checksum.write_text(checksum.read_text(encoding="utf-8") + "not-a-checksum-line\n", encoding="utf-8")
            errors = verify_release_bundle(out)
            self.assertTrue(any(f"{CHECKSUM_NAME}:5: malformed line" in error for error in errors))

    def test_package_requires_every_platform_bundle(self) -> None:
        with _temporary_directory() as temp_dir:
            temp = Path(temp_dir)
            source = temp / "dist"
            _build_all(source)
            dice_bundle = bundle_name("dice", unified_version())
            (source / "dice" / dice_bundle).unlink()
            with self.assertRaises(SystemExit) as raised:
                package_release(source, temp / "release", COMMIT)
            self.assertIn("missing platform bundles", str(raised.exception))
            self.assertIn(dice_bundle, str(raised.exception))

    def test_reproducible_zip_rejects_unsafe_or_duplicate_members(self) -> None:
        with _temporary_directory() as temp_dir:
            path = Path(temp_dir) / "test.zip"
            for members in (
                [("a.txt", b"one"), ("a.txt", b"two")],
                [("../escape.txt", b"bad")],
                [("/absolute.txt", b"bad")],
            ):
                with self.subTest(members=members):
                    with self.assertRaises(ValueError):
                        write_reproducible_zip(path, members)
                    self.assertFalse(path.exists())


class VersionValidationTests(unittest.TestCase):
    def test_repository_versions_docs_and_code_metadata_agree(self) -> None:
        self.assertEqual(validate_all(), [])

    def test_mismatched_olivos_metadata_is_reported(self) -> None:
        with _temporary_directory() as temp_dir:
            fake_root = Path(temp_dir)
            shutil.copytree(ROOT / "platforms", fake_root / "platforms")
            shutil.copy2(ROOT / "README.md", fake_root / "README.md")
            app_path = fake_root / "platforms" / "olivos" / "GuimiRulePlugin" / "app.json"
            app = json.loads(app_path.read_text(encoding="utf-8"))
            app["version"] = "9.9.9"
            app_path.write_text(json.dumps(app, ensure_ascii=False, indent=2), encoding="utf-8")
            errors = validate_platform("olivos", root=fake_root)
            self.assertTrue(any("app.json: version '9.9.9' != VERSION" in error for error in errors))

    def test_mismatched_platform_versions_are_rejected_for_unified_release(self) -> None:
        with _temporary_directory() as temp_dir:
            fake_root = Path(temp_dir)
            shutil.copytree(ROOT / "platforms", fake_root / "platforms")
            shutil.copy2(ROOT / "README.md", fake_root / "README.md")
            (fake_root / "platforms" / "dice" / "VERSION").write_text("3.4.5\n", encoding="utf-8")
            errors = validate_all(root=fake_root)
            self.assertTrue(any("platform versions must match for a unified release" in error for error in errors))


class ReleasePlanTests(unittest.TestCase):
    versions = {"olivos": "1.2.0", "sealdice": "1.2.0", "dice": "1.2.0"}

    def test_version_tag_publishes_one_unified_release(self) -> None:
        plan = compute_plan("push", "refs/tags/v1.2.0", COMMIT, self.versions)
        self.assertEqual(
            plan,
            {
                "publish": True,
                "version": "1.2.0",
                "tag": "v1.2.0",
                "title": "诡秘之主 D20 跑团规则插件 v1.2.0",
                "sha": COMMIT,
            },
        )

    def test_tag_push_rejects_platform_wrong_or_branch_refs(self) -> None:
        bad_refs = (
            "refs/heads/main",
            "refs/tags/1.2.0",
            "refs/tags/v1.2.1",
            "refs/tags/olivos-v1.2.0",
            "refs/tags/sealdice-v1.2.0",
            "refs/tags/dice-v1.2.0",
        )
        for ref in bad_refs:
            with self.subTest(ref=ref):
                with self.assertRaises(ValueError):
                    compute_plan("push", ref, COMMIT, self.versions)

    def test_mixed_platform_versions_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            compute_plan(
                "workflow_dispatch",
                "refs/heads/master",
                COMMIT,
                {"olivos": "1.2.0", "sealdice": "1.2.0", "dice": "3.4.5"},
            )

    def test_workflow_dispatch_dry_run_controls_publish(self) -> None:
        dry = compute_plan("workflow_dispatch", "refs/heads/master", COMMIT, self.versions, dry_run=True)
        self.assertFalse(dry["publish"])
        self.assertEqual(dry["tag"], "v1.2.0")

        real = compute_plan("workflow_dispatch", "refs/heads/master", COMMIT, self.versions, dry_run=False)
        self.assertTrue(real["publish"])
        self.assertEqual(real["tag"], "v1.2.0")

        with self.assertRaises(ValueError):
            compute_plan("pull_request", "refs/pull/1/merge", COMMIT, self.versions)

    def test_helpers_validate_inputs(self) -> None:
        for value in (True, "true", "TRUE", "1", "yes", "Y", "on"):
            self.assertTrue(parse_bool(value))
        for value in (False, "false", "FALSE", "0", "no", "N", "off", ""):
            self.assertFalse(parse_bool(value))
        with self.assertRaises(ValueError):
            parse_bool("sometimes")

    def test_publish_verification_uses_rest_release_fields(self) -> None:
        workflow = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
        self.assertNotIn('gh release view "$TAG" --json', workflow)
        self.assertNotIn('release["isLatest"]', workflow)
        self.assertIn('/releases/tags/$TAG', workflow)
        self.assertIn('/releases/latest', workflow)


class ReleaseNotesTests(unittest.TestCase):
    def test_unified_notes_include_every_platform_bundle_install_and_changelog(self) -> None:
        version = unified_version()
        notes = build_release_notes(version)
        self.assertIn(f"# {release_title(version)}", notes)
        self.assertIn(f"`{release_tag(version)}`", notes)
        self.assertIn("GitHub 自动附带的 `Source code (zip/tar.gz)`", notes)
        self.assertIn("SHA256SUMS.txt", notes)
        self.assertIn("release-manifest.json", notes)
        self.assertNotIn("也可直接下载", notes)
        self.assertNotIn("分别下载两个独立文件", notes)
        for platform in PLATFORM_ORDER:
            with self.subTest(platform=platform):
                section = extract_changelog_section(platform, version)
                self.assertIn(f"`{bundle_name(platform, version)}`", notes)
                self.assertIn(section, notes)
                self.assertNotIn("## [", section)
        for old_tag in ("olivos-v", "sealdice-v", "dice-v"):
            self.assertNotIn(old_tag, notes)

    def test_missing_version_section_is_an_error(self) -> None:
        with self.assertRaises(ValueError):
            extract_changelog_section("olivos", "99.99.99")


if __name__ == "__main__":
    unittest.main()
