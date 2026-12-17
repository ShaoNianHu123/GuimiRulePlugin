# 诡秘之主 D20 规则 —— Dice!（Lua）移植版

当前统一版本：**1.2.0**。发布页：[dice-v1.2.0](https://github.com/ShaoNianHu123/GuimiRulePlugin/releases/tag/dice-v1.2.0)。

原 [OlivOS GuimiRulePlugin](https://github.com/ShaoNianHu123/GuimiRulePlugin) 的 **Dice! Lua 移植版**；原独立仓库为 [GuimiRulePlugin-Dice](https://github.com/ShaoNianHu123/GuimiRulePlugin-Dice)。适用于 [Dice!](https://github.com/Dice-Developer-Team/Dice)。1.2.0 是迁入统一仓库后的版本，对应迁移前逻辑基线 **v1.1.3**，本版未改业务逻辑。

> ！！注意！！本插件使用 AI 辅助编程，使用前请自行测试。

## 支持特性

- 属性生成（3.5 版 8 项 / 4.0 预览版 9 项，每项 2d3）与 D20 检定（`.gm`、`.gmb`、`.gmp`、`.gm 优势/劣势`）
- 手动加值 `.gm力量+2` / 绝对指定 `.gm力量5` / 改判属性 `.gm驯兽/教育` / 加值累加 `.gm格斗+2+3+4`
- 技能自动匹配关联属性、手动输入技能等级加值、大成功（rd20=20）/ 大失败（rd20=1）
- SC 理智检定与半疯 / 真疯 / 失控阈值警告（**会写回**角色卡"理智"）
- `.gmri` 先攻检定和 `.gminit` 先攻列表；`.gmsn` 设置角色卡姓名
- 属性/技能/理智使用 Dice! 原生角色卡，`.st` 直接录入，无需额外录卡命令

> `.gmst` 是海豹（SealDice）版的命令，Dice! 版没有；请使用 Dice! 原生 `.pc` / `.st`。`.gminit` 在 Dice! 版写入群配置 `guimi_init_list`；`.gmri` 在群号非 0 时写入。跨平台差异见[三平台兼容性与差异矩阵](../../docs/compatibility-matrix.md)。

## 指令与录入

| 指令 | 说明 | 示例 |
|---|---|---|
| `.诡秘 [数量]` | 生成 3.5 版属性 | `.诡秘` `.诡秘 5` |
| `.诡秘4.0 [数量]` | 生成 4.0 预览版属性 | `.诡秘4.0` `.诡秘4.0 3` |
| `.gm <目标>` | D20 技能/属性检定 | `.gm力量` `.gm格斗` |
| `.gm 优势 <目标>` / `.gm 劣势 <目标>` | 奖励投 / 惩罚投 | `.gm 优势 力量` |
| `.gmb` / `.gmp` | 奖励投 / 惩罚投 | `.gmb力量` `.gmp格斗` |
| `.gmsc [成功损/失败损]` | 理智检定并写回新理智 | `.gmsc 1d2/1d4` |
| `.gmri` | 先攻检定（1d20 + 敏捷）并写入先攻列表 | `.gmri` |
| `.gminit [list/clr/del <名字>]` | 查看、清空、删除先攻列表项 | `.gminit list` |
| `.gmsn <名字>` | 设置角色卡姓名 | `.gmsn 克莱恩` |
| `.gm help` / `.gm帮助` | 帮助 | `.gm help` |

技能等级：`0 未受训 -4`、`1 受训 +2`、`2 熟练 +4`、`3 进阶 +5`、`4 精通 +6`、`5 博学 +7`、`6 大师 +8`。技能等级越界按 0..6 边界处理。

SC 默认成功损 1、失败损 1d2；判定成功条件为 `1d20 ≤ 当前理智`；半疯 `≤8`、真疯 `≤2`、失控 `≤0`（且需从阈值之上跨过），**没有**海豹版独有的 `≤4` 失控征兆一档。与 OlivOS/海豹的逐项差异以兼容性矩阵为准。

帮助文本 `HELP_TEXT` 内仍显示旧版 `v1.1.0` 及历史命令说明，这是迁移前已有的文本，本版未修改；脚本运行时头部版本为 `1.2.0`。

## 安装

从 [dice-v1.2.0 发布页](https://github.com/ShaoNianHu123/GuimiRulePlugin/releases/tag/dice-v1.2.0) 下载 `dice.guimiruleplugin1.2.0.zip`（内含 `guimi_rule.lua`），或直接下载独立的 `guimi_rule.lua`：

把 `guimi_rule.lua` 放入 Dice! 的 `plugin/` 目录，重启 Dice! 即可：

```text
[DiceData]
  └── plugin/
       └── guimi_rule.lua   ← 就这一个文件
```

发布附件可用 `SHA256SUMS.txt` / `release-manifest.json` 校验；GitHub 自动生成的 Source code 压缩包不是安装包。

## 数据录入

Dice! 原生支持 `.st` 录入角色卡，无需额外命令：

```text
.pc new 克莱恩          ← 1. 新建角色卡
.pc tag 克莱恩          ← 2. 绑定到本群
.st 力量 5              ← 3. 录入属性
.st 格斗 2              ← 4. 录入技能等级（0~6）
.st 序列 9
.st 消化 12
.gm 格斗                ← 5. 开始检定！
```

`.st` 数据写入 Dice! 角色卡，`.gm` 通过 `getPlayerCardAttr` 读取；理智检定会通过 `setPlayerCardAttr` 写回 "理智"。

## 与原 OlivOS 版的差异

| 方面 | OlivOS 版 | Dice! 版 |
|---|---|---|
| 语言 / 宿主 | Python / OlivOS + OlivaDiceCore | Lua / Dice! |
| 人物卡 | ODC pcCard 系统 | Dice! 原生角色卡（`getPlayerCardAttr`） |
| 模板 | ODC 模板 + `gm.json` 自动计算 | Dice! 手动录入/维护属性；无 `.gm 刷新` 自动计算命令 |
| 回复模板 | msgCustom 可编辑 | Lua 顶部模板常量（手动改脚本） |
| 群开关/权限 | ODC 群/频道权限检测 | 依赖 Dice! 自身权限系统 |
| 先攻列表 | ODC `groupInitList` 等设置 | 群配置 `guimi_init_list` 字符串 |
| SC 写回 | 不回写，只输出 | 写回角色卡"理智" |
| 额外命令 | 无 `.gminit`/`.gmsn` | 有 `.gminit`、`.gmsn` |

## 开发与测试

`platforms/dice/guimi_rule.lua` 是运行时单文件，无需构建。版本来源为 `platforms/dice/VERSION`，并同步到脚本头第 2 行。在仓库根目录：

```bash
lua5.4 platforms/dice/tests/test_guimi.lua
python tools/build_dice.py
python tools/package_release.py --platform dice --commit HEAD
```

测试用替身全局函数提供 `ranint`、角色卡/群配置存储和玩家名，不依赖真实 Dice!。没有 Lua 运行时则不能执行脚本测试；CI 在 Ubuntu 上安装 Lua 5.4，本地迁移环境另用嵌入式 Lua 5.5 跑通同一测试，真实宿主以其自身 Lua 运行时为准。`dist/` 不入库。发布步骤见[发布流程](../../docs/release-process.md)。

## 历史

旧版更新日志（v1.0.0–v1.1.3）保留在[本平台 CHANGELOG](CHANGELOG.md)的"迁移前历史"部分；原仓库 Releases 亦保留。
