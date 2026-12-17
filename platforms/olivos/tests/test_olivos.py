"""Offline regression tests for platforms/olivos (no OlivaDiceCore install required)."""

from __future__ import annotations

import sys
import types
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
PACKAGE_DIR = ROOT / "platforms" / "olivos" / "GuimiRulePlugin"

# Import the real modules under their runtime package name without executing
# GuimiRulePlugin/__init__.py, which imports OlivaDiceCore and OlivOS.
_package = types.ModuleType("GuimiRulePlugin")
_package.__path__ = [str(PACKAGE_DIR)]  # type: ignore[attr-defined]
sys.modules.setdefault("GuimiRulePlugin", _package)

from GuimiRulePlugin import config, function, msgCustom, utils  # noqa: E402


class FakePcCard:
    def __init__(self, cards):
        self.cards = cards
        self.calls = []
        self.writes = []

    def pcCardDataGetBySkillName(self, pcHash, name, hagID):
        self.calls.append((pcHash, name, hagID))
        return self.cards.get(pcHash, {}).get(name)


class FakeInitModel:
    def __init__(self):
        self.calls = []

    def setUserConfigForInit(self, **kwargs):
        self.calls.append(kwargs)


class FakeODC:
    def __init__(self, cards):
        self.pcCard = FakePcCard(cards)
        self.msgReplyModel = FakeInitModel()


class OlivOSBase(unittest.TestCase):
    cards = {
        "力量": 5,
        "教育": 7,
        "格斗": 1,
        "敏捷": 4,
        "意志": 6,
        "灵感": 6,
        "侦查": 1,
        "理智": 15,
    }

    def setUp(self):
        self.odc = FakeODC({"pc": dict(self.cards), "nocard": {}})
        old_odc = function._ODC
        function._ODC = self.odc
        self.addCleanup(setattr, function, "_ODC", old_odc)

    def roll(self, *values):
        patcher = patch.object(function.random, "randint", side_effect=list(values))
        patcher.start()
        self.addCleanup(patcher.stop)

    def check(self, *values, target="力量", **kwargs):
        self.roll(*values)
        return function.perform_d20_check("pc", "hag", target, "克莱恩", **kwargs)


class TestConfigAndGeneration(OlivOSBase):
    def test_attributes_and_skill_tables_are_unchanged(self):
        self.assertEqual([a["name"] for a in config.attrs_v3],
                         ["力量", "体质", "敏捷", "魅力", "灵感", "意志", "教育", "幸运"])
        self.assertEqual([a["name"] for a in config.attrs_v4],
                         ["力量", "体质", "敏捷", "心灵", "智力", "灵感", "精神", "意志", "幸运"])
        self.assertEqual(config.SKILL_ATTR_MAP["格斗"], "力量")
        self.assertEqual(config.SKILL_ATTR_MAP["侦察"] if "侦察" in config.SKILL_ATTR_MAP else None, None)
        self.assertEqual(config.SKILL_ATTR_MAP["侦查"], "灵感")
        self.assertEqual(config.SKILL_ATTR_MAP["厨艺"], "灵感")
        self.assertEqual(config.SKILL_ALIAS_MAP["侦察"], "侦查")
        self.assertEqual(config.SAN_ATTR_NAMES, ["理智", "san", "SAN", "sanity"])

    def test_v3_attribute_generation_uses_two_d3_per_attribute(self):
        self.roll(*([1, 2] * 10))
        text = function.build_attr_reply("克莱恩", 1, is_v4=False)
        self.assertEqual(
            text,
            "<克莱恩>命运的馈赠在暗处已标注好了价码：\n\n"
            "力量:3 体质:3 敏捷:3\n魅力:3 灵感:3 意志:3\n教育:3 幸运:3\n［21/24］",
        )

    def test_v4_attribute_generation_has_nine_attrs_and_note(self):
        self.roll(*([2, 2] * 10))
        text = function.build_attr_reply("克莱恩", 1, is_v4=True)
        self.assertIn("力量:4 体质:4 敏捷:4\n心灵:4 智力:4 灵感:4\n精神:4 意志:4 幸运:4", text)
        self.assertIn("［32/36］", text)
        self.assertTrue(text.endswith("（4.0属性为测试内容，非最终版本）"))

    def test_skill_level_clamps_and_matches_rulebook_table(self):
        expected = [("未受训", -4), ("受训", 2), ("熟练", 4), ("进阶", 5),
                    ("精通", 6), ("博学", 7), ("大师", 8)]
        for value in range(-2, 10):
            self.assertEqual(function._parse_skill_level(value), expected[min(max(value, 0), 6)])
        # The old config.SKILL_LEVEL_BONUS table is intentionally unused.
        self.assertNotEqual(config.SKILL_LEVEL_BONUS["受训"], 2)


class TestManualParsing(OlivOSBase):
    def test_manual_modifier_forms(self):
        cases = {
            "力量+5": ("力量", 5, "adjust", None, None, None),
            "格斗-2": ("格斗", -2, "adjust", None, None, None),
            "格斗+2+3": ("格斗", 5, "adjust", None, None, None),
            "力量5": ("力量", 5, "absolute", None, None, None),
            "驯兽/教育": ("驯兽", None, None, "教育", None, None),
            "格斗+3/灵感": ("格斗", 3, "adjust", "灵感", None, None),
            "力量 adv": ("力量", None, None, None, "adv", None),
            "格斗 dis": ("格斗", None, None, None, "dis", None),
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(function._parse_manual_modifier(raw), expected)

    def test_command_parsers(self):
        self.assertEqual(utils.parse_gm_command(".gm 优势 力量"),
                         {"is_gm": True, "target": "力量", "error": None, "roll_mode": "adv"})
        self.assertEqual(utils.parse_gmb_command(".gmb力量"),
                         {"is_gm": True, "target": "力量", "error": None, "roll_mode": "adv"})
        self.assertEqual(utils.parse_gmp_command(".gmp格斗"),
                         {"is_gm": True, "target": "格斗", "error": None, "roll_mode": "dis"})
        sc = utils.parse_sc_command(".gmsc 1d2/1d4")
        self.assertEqual((sc["is_sc"], sc["loss_on_success"], sc["loss_on_fail"]), (True, "1d2", "1d4"))
        default_sc = utils.parse_sc_command(".gmsc")
        self.assertEqual((default_sc["loss_on_success"], default_sc["loss_on_fail"]), (None, None))
        self.assertTrue(utils.parse_gmri_command(".gmri")["is_gmri"])
        self.assertEqual(utils.parse_command(".诡秘4.0 3")["sub_cmd"], "attr_v4")
        self.assertEqual(utils.parse_command(".诡秘4.0 3")["count"], 3)


class TestD20(OlivOSBase):
    def test_attribute_check_text(self):
        text = self.check(12)
        self.assertEqual(
            text,
            "<克莱恩>对【力量】进行检定：\n"
            "rd20(12) + 力量(5)\n"
            "= 17",
        )

    def test_skill_check_includes_linked_attr_and_level(self):
        text = self.check(10, target="格斗")
        self.assertEqual(
            text,
            "<克莱恩>对【格斗】进行检定：\n"
            "rd20(10) + 力量(5) + 技能格斗(受训:+2)\n"
            "= 17",
        )

    def test_advantage_takes_max_and_disadvantage_takes_min(self):
        adv = self.check(4, 18, roll_mode="adv")
        self.assertIn("<克莱恩>对【力量】进行检定：【奖励投】4/18→取高→18", adv)
        self.assertIn("rd20(18) + 力量(5)", adv)
        self.assertIn("= 23", adv)

        dis = self.check(9, 3, roll_mode="dis")
        self.assertIn("<克莱恩>对【力量】进行检定：【惩罚投】9/3→取低→3", dis)
        self.assertIn("rd20(3) + 力量(5)", dis)
        self.assertIn("= 8", dis)

    def test_manual_skill_modifier_and_override(self):
        text = self.check(10, target="格斗", extra_skill=2, override_attr="教育")
        self.assertEqual(
            text,
            "<克莱恩>对【格斗】进行检定：【手动】\n"
            "rd20(10) + 教育(7) + 技能格斗(卡片受训:+2 + 调整+2)\n"
            "= 21",
        )

    def test_absolute_attr_is_marked_manual(self):
        text = self.check(10, absolute_attr=5)
        self.assertEqual(
            text,
            "<克莱恩>对【力量】进行检定：【手动】\n"
            "rd20(10) + 力量(5 手动指定)\n"
            "= 15",
        )

    def test_absolute_skill_value_is_a_level_code(self):
        text = self.check(10, target="格斗", absolute_skill=3)
        self.assertIn("技能格斗(手动指定 等级3 进阶:+5)", text)
        self.assertIn("= 20", text)

    def test_critical_success_and_failure_lines(self):
        success = self.check(20)
        self.assertTrue(success.endswith("= 25\n『大成功！』命运的眷顾将降临于你。".replace("将", "")))
        failure = self.check(1)
        self.assertTrue(failure.endswith("= 6\n『大失败！』命运对你露出了恶意的微笑。"))

    def test_handle_gm_command_routes_manual_modifiers(self):
        self.roll(*([10] * 6))
        plain = function.handle_gm_command("pc", "hag", "力量", "克莱恩")
        self.assertIn("rd20(10) + 力量(5)", plain)

        override = function.handle_gm_command("pc", "hag", "格斗+2/教育", "克莱恩")
        self.assertIn("rd20(10) + 教育(7) + 技能格斗(卡片受训:+2 + 调整+2)", override)
        self.assertIn("= 21", override)

        absolute = function.handle_gm_command("pc", "hag", "力量5", "克莱恩")
        self.assertIn("rd20(10) + 力量(5 手动指定)", absolute)

        # _parse_manual_modifier supports an English " adv" suffix on raw targets.
        adv = function.handle_gm_command("pc", "hag", "力量 adv", "克莱恩")
        self.assertIn("【奖励投】10/10→取高→10", adv)
        self.assertEqual(adv.count("rd20(10)"), 1)
        self.assertIn("rd20(10) + 力量(5)", adv)

    def test_skill_alias_and_chinese_advantage_prefix(self):
        self.roll(10)
        text = function.handle_gm_command("pc", "hag", "侦察", "克莱恩")
        self.assertIn("<克莱恩>对【侦查】进行检定：", text)
        self.assertIn("rd20(10) + 灵感(6) + 技能侦查(受训:+2)", text)
        self.assertIn("= 18", text)

        parsed = utils.parse_gm_command(".gm 优势 侦察")
        self.assertEqual(parsed["target"], "侦察")
        self.assertEqual(parsed["roll_mode"], "adv")
        self.roll(4, 18)
        adv = function.handle_gm_command("pc", "hag", parsed["target"], "克莱恩", roll_mode=parsed["roll_mode"])
        self.assertIn("【奖励投】4/18→取高→18", adv)
        self.assertIn("rd20(18) + 灵感(6) + 技能侦查(受训:+2)", adv)

    def test_excluded_fields_are_rejected_before_rolling(self):
        text = function.handle_gm_command("pc", "hag", "血量", "克莱恩")
        self.assertEqual(
            text,
            '<克莱恩> "血量" 是衍生属性或特殊字段，无法直接检定。\n'
            "请使用 .gm <技能/属性名>，如 .gm 力量 或 .gm 格斗",
        )
        self.assertEqual(self.odc.pcCard.calls, [])

    def test_help_is_text_only(self):
        text = function.handle_gm_command("pc", "hag", "help", "克莱恩")
        self.assertTrue(text.startswith("【诡秘之主D20规则 - 帮助】"))
        self.assertIn(".gmri", text)
        self.assertEqual(self.odc.pcCard.calls, [])


class TestSanCheck(OlivOSBase):
    def test_success_plain_number_loss_falls_back_to_d2_in_python(self):
        # Migration-baseline quirk: _parse_dice_expr only accepts xdY notation;
        # default success loss "1" (and any plain number) is rolled as 1d2.
        self.roll(12, 2)
        text = function.perform_san_check("pc", "hag", "克莱恩")
        self.assertEqual(
            text,
            "<克莱恩>进行理智检定：\n"
            "rd20(12) vs 理智(15)\n"
            "12 ≤ 15，【理智检定成功】\n"
            "损失理智: 1 = 2\n"
            "理智变化: 15 → 13",
        )
        self.assertFalse(hasattr(self.odc.pcCard, "pcCardDataSetBySkillName"))

    def test_failure_with_explicit_damage_dice(self):
        self.roll(18, 4)
        text = function.perform_san_check("pc", "hag", "克莱恩", "1d2", "1d4")
        self.assertIn("18 > 15，【理智检定失败】", text)
        self.assertIn("损失理智: 1d4 = 4", text)
        self.assertIn("理智变化: 15 → 11", text)
        self.assertNotIn("半疯", text)

    def test_half_mad_true_mad_and_lost_thresholds(self):
        self.odc.pcCard.cards["pc"]["理智"] = 9
        self.roll(18, 2)
        half = function.perform_san_check("pc", "hag", "克莱恩", "1", "1d2")
        self.assertIn("理智变化: 9 → 7", half)
        self.assertIn("【半疯】", half)
        self.assertNotIn("【真疯】", half)

        self.odc.pcCard.cards["pc"]["理智"] = 3
        self.roll(10, 2)
        true_mad = function.perform_san_check("pc", "hag", "克莱恩", "1", "1d2")
        self.assertIn("理智变化: 3 → 1", true_mad)
        self.assertIn("【真疯】", true_mad)
        self.assertNotIn("【半疯】", true_mad)

        self.odc.pcCard.cards["pc"]["理智"] = 2
        self.roll(10, 2)
        lost = function.perform_san_check("pc", "hag", "克莱恩", "1", "1d2")
        self.assertIn("理智变化: 2 → 0", lost)
        self.assertIn("【失控】", lost)
        self.assertNotIn("【真疯】", lost)
        self.assertNotIn("【半疯】", lost)

    def test_san_fallback_is_ten_plus_will(self):
        self.odc.pcCard.cards["nocard"] = {"意志": 6}
        self.roll(10, 2)
        text = function.perform_san_check("nocard", "hag", "无卡")
        self.assertIn("rd20(10) vs 理智(16)", text)
        self.assertIn("理智变化: 16 → 14", text)

    def test_invalid_explicit_loss_falls_back_to_d2(self):
        self.odc.pcCard.cards["pc"]["理智"] = 15
        self.roll(18, 1)  # d20 then fallback 1d2
        text = function.perform_san_check("pc", "hag", "克莱恩", "1", "bad")
        self.assertIn("损失理智: bad = 1", text)
        self.assertIn("理智变化: 15 → 14", text)


class TestInitiative(OlivOSBase):
    def test_ri_check_rolls_and_registers_odc_init_data(self):
        self.roll(12)
        event = SimpleNamespace(
            bot_info=SimpleNamespace(hash="bot-hash"),
            platform={"platform": "qq"},
            data=SimpleNamespace(user_id="user-1", host_id="host-1", group_id="group-1"),
        )
        text = function.ri_check(event, "pc", "hag", "克莱恩")
        self.assertEqual(text, "<克莱恩>先攻检定：rd20(12) + 敏捷(4) = 16  已加入先攻列表")
        self.assertEqual(self.odc.msgReplyModel.calls, [
            {
                "tmp_hagID": "host-1|group-1",
                "tmp_pc_platform": "qq",
                "bot_hash": "bot-hash",
                "config_key": "groupInitList",
                "init_name": "克莱恩",
                "init_value": 16,
            },
            {
                "tmp_hagID": "host-1|group-1",
                "tmp_pc_platform": "qq",
                "bot_hash": "bot-hash",
                "config_key": "groupInitParaList",
                "init_name": "克莱恩",
                "init_value": "rd20+敏捷(4)",
            },
            {
                "tmp_hagID": "host-1|group-1",
                "tmp_pc_platform": "qq",
                "bot_hash": "bot-hash",
                "config_key": "groupInitUserList",
                "init_name": "克莱恩",
                "init_value": {"userId": "user-1", "platform": "qq"},
            },
        ])

    def test_ri_check_without_host_id_uses_group_id(self):
        self.roll(1)
        event = SimpleNamespace(
            bot_info=SimpleNamespace(hash="b"),
            platform={"platform": "qq"},
            data=SimpleNamespace(user_id="u", host_id=None, group_id="g"),
        )
        text = function.ri_check(event, "pc", "hag", "无名")
        self.assertEqual(text, "<无名>先攻检定：rd20(1) + 敏捷(4) = 5  已加入先攻列表")
        self.assertTrue(all(call["tmp_hagID"] == "g" for call in self.odc.msgReplyModel.calls))


class TestTemplateRendering(OlivOSBase):
    def test_default_template_rendering(self):
        self.assertEqual(msgCustom.render("strGMD20Result", total=7), "= 7")
        self.assertEqual(msgCustom.render("strGMAttrTitle", nick="甲"), "<甲>命运的馈赠在暗处已标注好了价码：")
        self.assertEqual(
            msgCustom.render("strGMD20TagManual"),
            "【手动】",
        )

    def test_unknown_template_renders_empty(self):
        self.assertEqual(msgCustom.render("not-a-template", x=1), "")


if __name__ == "__main__":
    unittest.main()
