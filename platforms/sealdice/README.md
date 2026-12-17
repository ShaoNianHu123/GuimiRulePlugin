# 诡秘之主 D20 规则 —— 海豹（SealDice）移植版

当前统一版本：**1.2.0**。发布页：[sealdice-v1.2.0](https://github.com/ShaoNianHu123/GuimiRulePlugin/releases/tag/sealdice-v1.2.0)。

原 [GuimiRulePlugin](https://github.com/ShaoNianHu123/GuimiRulePlugin)（OlivOS/Python）的 SeaDice JavaScript 移植版；原独立仓库为 [GuimiRulePlugin-Seal](https://github.com/ShaoNianHu123/GuimiRulePlugin-Seal)。1.2.0 是迁入统一仓库后的版本，对应迁移前逻辑基线 **v1.0.1**，本版未改业务逻辑。

> ⚠️ 声明：本项目由 AI 辅助编程完成，使用前请自行测试。

## 指令列表

| 指令 | 功能 | 示例 |
|------|------|------|
| `.诡秘` | 生成 1 套 3.5 版属性（8项，2d3） | `.诡秘` `.诡秘5` |
| `.诡秘4.0` | 生成 1 套 4.0 预览版属性（9项） | `.诡秘4.0` |
| `.gm <目标>` | D20 技能/属性检定 | `.gm力量` `.gm格斗` |
| `.gmb <目标>` | 奖励投（2d20 取高） | `.gmb力量` |
| `.gmp <目标>` | 惩罚投（2d20 取低） | `.gmp格斗` |
| `.gmsc [成功损/失败损]` | 理智检定（SC） | `.gmsc` `.gmsc 1d2/1d4` |
| `.gmri` | 先攻检定（rd20 + 敏捷），写入先攻列表 | `.gmri` |
| `.gminit list/clr` | 先攻列表查看/清空（`del` 为旧实现的既有边界，见下） | `.gminit list` `.gminit clr` |
| `.gmst <属性> [值]` | 录入/查看属性 | `.gmst 力量 5` `.gmst 幸运5` |

| 能力 | 说明 |
|---|---|
| 手动加值 | `.gm力量+2`、`.gm格斗-1`、`.gm格斗+2+3+4` |
| 绝对指定 | `.gm力量5`（替换卡片值） |
| 改判属性 | `.gm驯兽/教育` |
| 奖励/惩罚投 | `.gm 优势力量`、`.gm 劣势格斗`（按宿主空白分参，优势/劣势与目标之间不加空格） |
| 批量录卡 | `.gmst 力量7体质6敏捷6魅力7灵感7意志6教育6幸运6理智16...` |
| 查看属性 | `.gmst 力量` |

### 判定规则

| 判定 | 条件 |
|------|------|
| 大成功 | rd20 = 20 |
| 大失败 | rd20 = 1 |
| SC 成功 | rd20 ≤ 理智 |
| 半疯 | 理智 ≤ 8（且变化前 > 8） |
| 失控征兆 | 理智 ≤ 4（且变化前 > 4）**（仅海豹版有这一档）** |
| 真疯 | 理智 ≤ 2（且变化前 > 2） |
| 失控 | 理智 ≤ 0（且变化前 > 0） |

### 技能等级加值

| 等级 | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|---|
| 名称 | 未受训 | 受训 | 熟练 | 进阶 | 精通 | 博学 | 大师 |
| 加值 | -4 | +2 | +4 | +5 | +6 | +7 | +8 |

技能与属性映射见 `guimi_rule.js` 的 `SKILL_ATTR_MAP`（95 个键，含别名）。海豹版 `.gm` 目标支持精确匹配、技能/属性前缀匹配；`.gmst` 录入血量类属性时，在没有现成上限字段的情况下会自动补 `血量上限`。

### 关键行为提示

- `.gmsc` 会把新理智值写回变量 `$m理智`；成功/失败损失和阈值见上表，未提供损失时默认成功损 1、失败损 1d2；非法损失表达式返回 0 损失。
- `.gmri` 使用 `$g先攻列表`；`.gminit` 管理这个列表。列表是群变量，不是 Dice! 的群配置，也不是 ODC 的先攻结构。
- 宿主的命令参数按空白分割：`.gm 优势 力量` 实际只把 `优势` 当第一参数（会提示缺目标），请用 `.gm 优势力量`；`.gminit del <名字>` 只会收到 `del`，当前没有可靠的无空格替代；`.诡秘4.0 2` 也会忽略空格后的数量。它们都是旧版已有的边界，1.2.0 不修复，详见差异矩阵。
- 读取理智时先尝试 `$m` 变量和 `seal.format` 中的"理智/san/sanity"等键，缺失时回退 `10 + 意志`。
- 命令解析以半角 `.` 前缀为准；本版不调整既有帮助/错误文本。

完整差异见[三平台兼容性与差异矩阵](../../docs/compatibility-matrix.md)。

## 安装

从 [sealdice-v1.2.0 发布页](https://github.com/ShaoNianHu123/GuimiRulePlugin/releases/tag/sealdice-v1.2.0) 下载 `sealdice.guimiruleplugin1.2.0.zip`（内含 `guimi_rule.js`），或直接下载独立的 `guimi_rule.js`：

1. 将 `guimi_rule.js` 放入 SealDice 的 `data/plugin/` 目录。
2. 重启 SealDice，或在 WebUI 中重载 JavaScript 插件。
3. 在群内使用 `.ext GuimiRulePlugin on` 开启扩展。

发布附件可用 `SHA256SUMS.txt` / `release-manifest.json` 校验；GitHub 自动生成的 Source code 压缩包不是安装包。

## 可配置模板

在 WebUI「扩展功能 → JavaScript 插件 → GuimiRulePlugin」中可编辑 **27 个** `T_*` 回复模板（以源码实际 `seal.ext.registerStringConfig` 调用为准；旧 README 所写"20 个"已过时并在此更正）。

## 开发与测试

`platforms/sealdice/guimi_rule.js` 是运行时单文件，无需构建。版本来自 `platforms/sealdice/VERSION`，并同步到脚本头部 `@version`、`ext.version`。在仓库根目录：

```bash
node --check platforms/sealdice/guimi_rule.js
node platforms/sealdice/tests/plugin.test.js
python tools/build_sealdice.py
python tools/package_release.py --platform sealdice --commit HEAD
```

测试用 Node.js 标准库加载脚本并用替身 `seal` 对象固定变量、随机数与配置，不依赖真实 SealDice。`dist/` 不入库。发布步骤见[发布流程](../../docs/release-process.md)。

## 参考

- [GuimiRulePlugin](https://github.com/ShaoNianHu123/GuimiRulePlugin) — 统一仓库与 OlivOS 原版
- [GuimiRulePlugin-Seal](https://github.com/ShaoNianHu123/GuimiRulePlugin-Seal) — 迁移前独立仓库（历史保留）
- [GuimiRulePlugin-Dice](https://github.com/ShaoNianHu123/GuimiRulePlugin-Dice) — Dice! Lua 移植版（历史保留）
