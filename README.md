# 诡秘之主 D20 跑团规则插件（琉璃版）

面向《诡秘之主》TRPG 的跑团辅助插件，支持 **OlivOS**、**SealDice（海豹）** 和 **Dice!** 三个平台

> **⚠️ AI 辅助编程声明**：本项目使用 AI 辅助编程完成，开发过程中使用了 [OlivOS-Plugin-Skill](https://github.com/Desom-fu/OlivOS-Plugin-Skill) 项目的插件。使用前请自行测试。

## 主要功能

- **人物属性生成**：3.5 版 8 项属性、4.0 预览版 9 项属性，一键随机生成。
- **D20 技能／属性检定**：自动匹配技能关联属性，支持奖励投、惩罚投、手动加减值、绝对指定、改判关联属性和技能等级加值。
- **理智检定**：支持自定义成功／失败损失，并提示半疯、真疯等阈值。
- **先攻**：进行敏捷先攻检定并记录结果。
- **平台适配**：OlivOS 版配合 ODC 人物卡使用，Dice! 版使用原生角色卡，SealDice 版可直接录入属性。

> 三个平台的命令与行为有少量差异，具体以各平台说明为准。

## 下载安装

当前版本：**1.2.0**，三端安装包统一发布在 [v1.2.0](https://github.com/ShaoNianHu123/GuimiRulePlugin/releases/tag/v1.2.0)。请下载下表中对应平台的安装包；GitHub 自动生成的 Source code 压缩包不是安装包。

| 平台 | 安装包 | 安装方法 |
| --- | --- | --- |
| OlivOS（Python） | [olivos.guimiruleplugin1.2.0.zip](https://github.com/ShaoNianHu123/GuimiRulePlugin/releases/download/v1.2.0/olivos.guimiruleplugin1.2.0.zip) | 需先安装 OlivOS 与 OlivaDiceCore。解压后把 `GuimiRulePlugin.opk` 放入 OlivOS 的 `plugin/` 目录，把 `gm.json` 放入 OlivaDiceCore 的人物卡模板目录。 |
| SealDice／海豹（JavaScript） | [sealdice.guimiruleplugin1.2.0.zip](https://github.com/ShaoNianHu123/GuimiRulePlugin/releases/download/v1.2.0/sealdice.guimiruleplugin1.2.0.zip) | 解压后把 `guimi_rule.js` 放入 SealDice 的 `data/plugin/` 目录，重载插件，再在群内发送 `.ext GuimiRulePlugin on` 开启。 |
| Dice!（Lua） | [dice.guimiruleplugin1.2.0.zip](https://github.com/ShaoNianHu123/GuimiRulePlugin/releases/download/v1.2.0/dice.guimiruleplugin1.2.0.zip) | 解压后把 `guimi_rule.lua` 放入 Dice! 的 `plugin/` 目录，重启 Dice! 即可。 |

同一 Release 还附有 `release-manifest.json` 和 `SHA256SUMS.txt`，可用于校验安装包。

各平台的完整安装步骤、数据录入和指令列表见：[OlivOS 说明](platforms/olivos/README.md) · [SealDice 说明](platforms/sealdice/README.md) · [Dice! 说明](platforms/dice/README.md)。

## 快速上手

```text
.诡秘              # 随机生成一套人物属性
.gm力量            # 进行 D20 力量检定
.gmsc 1d2/1d4      # 理智检定：成功损失 1d2，失败损失 1d4
.gm help           # 查看全部指令
```

---

插件脚本沿用原 MIT 许可；规则书版权归原作者及相关权利人所有。
