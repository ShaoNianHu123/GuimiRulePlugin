# 三平台兼容性与差异矩阵

> 适用版本：OlivOS / SealDice / Dice! 均为 1.2.0。
> 基线：迁移前的 OlivOS v1.1.2、SealDice v1.0.1、Dice! v1.1.3。
> 本文描述的是**迁移前就已存在**的行为。1.2.0 只改版本元数据与仓库结构，不修复下列差异。

## 结论

"三个项目是同一个插件"在**产品/规则目的**上成立：三者都服务《诡秘之主 D20》规则，核心命令、属性表、技能等级加值、D20 检定点名与 SC 主流阈值高度一致，面向同一群跑团用户。

在**实现与可观察行为**上，这个判断不成立为"完全相同的插件"：

- 三端使用不同语言、不同宿主 API、不同人物卡存储；
- 同一命令在不同平台有不同副作用（尤其 SC 是否写回、先攻列表的存储）；
- 命令集合、拦截字段、别名、帮助文本和部分阈值/默认值不同；
- 三端各自维护模板和配置，不能假设改一端会自动同步另外两端。

所以合并后可以统一规则资料、测试约定和发布，但**运行时实现应保留为三个独立适配层**；在这些差异未逐项决定并经过真实宿主验收前，不应抽共享业务库或强行对齐行为。

## 运行平台与入口

| 项目 | 运行平台 | 入口 | 注册/路由方式 | 对外接口 |
|---|---|---|---|---|
| OlivOS | OlivOS + OlivaDiceCore，Python 插件 | `platforms/olivos/GuimiRulePlugin/__init__.py`、`main.py` | `app.json` 声明插件；`Event` 类接收群/私聊事件，交 `msgReply.unity_reply` 路由 | `.诡秘`、`.gm`、`.gmb`、`.gmp`、`.gmsc`、`.gmri`、`.gm help`；读取 ODC 人物卡与模板，写入 ODC 先攻配置、初始化模板默认值；`gm.json` 提供 ODC 人物卡模板 |
| SealDice | SealDice 的 JavaScript 扩展环境 | `platforms/sealdice/guimi_rule.js` | `seal.ext.new('GuimiRulePlugin', ...)` 注册扩展；`seal.ext.newCmdItemInfo()` 的 8 个命令写入 `ext.cmdMap` | `.诡秘`、`.gm`、`.gmb`、`.gmp`、`.gmsc`、`.gmri`、`.gminit`、`.gmst`；`seal.ext.registerStringConfig` 注册 27 个 `T_*` 模板键；变量读写经 `seal.vars` / `seal.format` |
| Dice! | Dice! 的 Lua 插件环境 | `platforms/dice/guimi_rule.lua` | 文件底部的 `msg_order` 把 `.诡秘`、`.gm` 等前缀映射到 `gm_handle_guimi` / `gm_handle_gm_family` | `.诡秘`、`.gm`、`.gmb`、`.gmp`、`.gmsc`、`.gmri`、`.gmsn`、`.gminit`；`getPlayerCardAttr` / `setPlayerCardAttr`、`getUserConf` / `getGroupConf` / `setGroupConf` |

三端都没有可作为统一外部 SDK 的独立进程或网络 API：对外暴露的是宿主内的命令，以及宿主自己的回调/存储接口。`gm.json` 是 OlivOS 侧的 ODC 模板数据，不是 OlivOS 与其他平台共享的运行时配置。

## 共同遵循的规则核心

以下是三端都实现、语义基本一致的部分（细节差异见表后）：

- **属性**：3.5 版 8 项（力量、体质、敏捷、魅力、灵感、意志、教育、幸运），4.0 预览版 9 项（力量、体质、敏捷、心灵、智力、灵感、精神、意志、幸运）；每项 2d3，即两个 `1..3` 随机数相加。
- **技能等级**：`0 未受训 -4`、`1 受训 +2`、`2 熟练 +4`、`3 进阶 +5`、`4 精通 +6`、`5 博学 +7`、`6 大师 +8`；越界等级按边界处理。
- **D20 检定**：普通掷 1d20；奖励投（优势）掷 2 次取高；惩罚投（劣势）掷 2 次取低；自然 20 大成功、自然 1 大失败。
- **手写修正**：支持加值/减值累加、绝对指定、以 `/` 改判关联属性等写法；三端在边界写法上不完全一致，见下。
- **理智检定**：`d20 ≤ 当前理智` 为成功；`XdY` 形式伤害骰三端都可解析。失败默认损失为 `1d2`；成功默认损失与纯数字损失的处理见下文"理智损失表达式"（OlivOS 存在既有回退差异）。
- **疯狂阈值**：三端都有 `当前理智 ≤ 0 且之前 > 0 → 失控`、`≤ 2 且之前 > 2 → 真疯`、`≤ 8 且之前 > 8 → 半疯` 的警告；海豹版另有 `≤ 4 且之前 > 4 → 失控征兆`。
- **先攻**：`.gmri` 为 `1d20 + 敏捷`。

技能与属性映射三端总体同源，但键数量和个别值有名称/别名差异。OlivOS 通过 `SKILL_ALIAS_MAP` 让"侦察"在读取卡片时回退到"侦查"；Dice! 有双向的 `SKILL_ALIASES`；SealDice 的 `getCardSkill` 只读输入名，没有技能别名回退（其 `SKILL_ATTR_MAP` 同时列出"侦察"与"侦查"，仍不能替代卡片别名读取）。修改映射时需逐端核对。

## 逐项行为差异

### 1. 命令集合

| 能力 | OlivOS | SealDice | Dice! |
|---|---|---|---|
| `.诡秘 [数量]` / `.诡秘4.0 [数量]` | 有 | 有；还支持在 `诡秘` 后追加技能目标而转检定 | 有；解析逻辑与 JavaScript 版不同 |
| `.gm <目标>`、`.gmb`、`.gmp`、`.gmsc`、`.gmri` | 有 | 有 | 有 |
| `.gm 优势/劣势` | 有 | 有 | 有 |
| `.gm help` / `.诡秘 help` | 有，优先拦截 | 有，`.诡秘` 返回帮助对象；`.gm help/帮助` 输出帮助文本 | 有，`.gm help/帮助`；帮助文本内仍显示旧版 `v1.1.0` |
| `.gminit list/clr/del <名字>` | **无独立命令**；`.gmri` 只写入 ODC 先攻结构 | 有，读写群变量 `$g先攻列表` | 有，读写群配置 `guimi_init_list` |
| `.gmst <属性> [值]` / 批量录入 | **无** | 有（数组解析、自动同步部分血量上限） | **无**；推荐用 Dice! 原生 `.st` 录入 |
| `.gmsn <名字>` | **无** | 已移除 | 有，写回角色卡"姓名" |

### 2. 人物卡与状态读写

| 项目 | OlivOS | SealDice | Dice! |
|---|---|---|---|
| 属性/技能读取 | OlivaDiceCore `pcCardDataGetBySkillName`，带技能别名候选 | `$m<名字>` 与 `seal.format` 读取；技能按最终目标名精确读 `$m`，无别名回退 | `getPlayerCardAttr`，支持技能别名表 |
| 属性/技能读取的"缺省值" | 属性按 0；技能忽略 `None` / 0，再走等级 | 优先非零值；找不到回退 0 | 属性以 `-999` 判断缺失并回退 0；技能值存在时可为 0 |
| 手动指定值 `+0` 是否算手动 | 传入即算手动（显示【手动】） | 显式非空且非 0 才算手动 | Lua 中 0 为真值，传入即算手动 |
| 理智读取 | 先尝试"理智/san/sanity"，跳过 0；否则 `10 + 意志`（意志 > 0）或 10 | 先尝试 `$m`/`format` 的 SAN 名称；否则 `10 + 意志` 或 10 | 先尝试角色卡 SAN 名称（存在即可为 0）；否则 `10 + 意志` 或 10 |
| SC 损害后是否写回理智 | **否**，只输出旧值/新值/警告 | **是**，`seal.vars.intSet('$m理智', newSan)` | **是**，`setPlayerCardAttr(..., '理智', newSan)` |
| 先攻数据去向 | ODC `msgReplyModel.setUserConfigForInit` 的三个字段：`groupInitList`、`groupInitParaList`、`groupInitUserList` | 群变量 `$g先攻列表`（字符串） | 群配置 `guimi_init_list`（字符串） |

### 3. 检定、修正与错误处理

- **随机源不同**：OlivOS 用 Python `random.randint`；SealDice 用 `Math.random`；Dice! 依赖宿主的 `ranint`。离线测试通过假随机/骰子桩验证算法，不把测试的序列当作真实平台概率证明。
- **D20 风格**：OlivOS 与 Dice! 使用 `random.randint(1,20)` / `ranint(1,20)`；SealDice 使用 `Math.floor(Math.random()*20)+1`。三者理论上均为均匀 1..20。
- **奖励/惩罚投标签和掷骰次序**：三端都显示两枚骰及取值；模板字符串与变量名各有平台风格。OlivOS 模板可经 ODC 自定义覆盖，SealDice 可经 27 个字符串配置键覆盖，Dice! 为 Lua 顶部常量。
- **理智损失表达式（重要）**：OlivOS 的 `_parse_dice_expr` 只识别 `^(\d*)\s*d\s*(\d+)$`；其他输入（包括默认成功损失 `1` 和任何纯数字）都回退为 `1d2`。因此 OlivOS 的 `.gmsc` 默认成功损失实际是随机 1~2，而不是固定 1；`.gmsc 2/3` 在该端也不表示固定值。SealDice 与 Dice! 的 `rollDiceExpr` / `roll_dice_expr` 接受纯数字为固定损失（默认成功 `1`、失败 `1d2`）；完全无法解析为数字的非空表达式返回 `0`。三端 `XdY` 骰子均正常解析。这是迁移前既有差异，1.2.0 未修复。
- **`.gmst` 与血量上限**：SealDice 在录入"血量/生命/生命值/hp/HP"且没有现成的上限字段时，会尝试自动写 `$m血量上限`；OlivOS 与 Dice! 没有这一自动行为。
- **技能等级越界**：三端都夹在 0..6；OlivOS 与 SealDice 对非数字/空值的回退细节不同，Dice! 用 Lua 真值判断，写测试时需分别覆盖。
- **拦截字段（GM_EXCLUDED_TARGETS）**：三端名单不完全相同。共同项包括序列、消化、位格、理智、血量、血量上限、灵性、灵性值、神性补正等；SealDice 额外包含消化度、生命值、生命值上限、灵体强度、移动力、物理防御、意志防御、体质防御、san/SAN/sanity 等，Dice! 名单更短。被拦截时输出的是硬编码提示（非可配置模板）。
- **技能别名**：OlivOS 有 `SKILL_ALIAS_MAP`（如 侦察→侦查、躲避→闪避、骑术→骑乘、搏斗→格斗、肉博→肉搏）和 `SKILL_ATTR_MAP`；Dice! 有双向的 `SKILL_ALIASES`（侦察↔侦查）；SealDice 的 `getCardSkill` 只按输入名读卡片，没有别名回退，尽管其 `SKILL_ATTR_MAP` 同时包含"侦察"和"侦查"。不能假定三者对错字、模糊输入的读取结果一致：例如卡片只有"侦查=1（受训）"时，`.gm侦察` 在 OlivOS / Dice! 得 `+2`，在 SealDice 得 `-4`。OlivOS 的目标模糊匹配另有"唯一编辑距离 ≤ 1"的候选逻辑，另两端的 fuzzy 匹配实现不同。
- **元气/先攻的副作用**：`.gmri` 在 OlivOS 写入 ODC 先攻数据；SealDice 向 `$g先攻列表` 追加 `名字=结果`；Dice! 向群配置 `guimi_init_list` 追加，且群 ID 为 0 时跳过写入。
- **前缀与字节处理**：Dice! 的 `msg_order` 同时列出半角 `.` 和全角 `。` 前缀，但处理函数按单字节截取首个字符。半角命令可用；全角前缀存在截断 UTF-8 多字节字符的风险，属于迁移前已有实现，本次不修复。实际使用建议先以半角 `.` 为准。
- **SealDice 参数按空白传递的既有边界**：按宿主的 `getArgN` 接口，`.gm 优势 力量` / `.gm 劣势 力量` 只会把 `优势` / `劣势` 作为第一个参数，实际得到"请指定技能或属性名称"提示而不是检定；`.gm 优势力量` 可以工作，`.gmb力量` / `.gmp力量` 也可以。`.gminit list` / `.gminit clr` 可用，但 `.gminit del <名称>` 只能把 `del` 传入，因而不进入删除分支（现有代码也没有可用的无空格写法；留待真实宿主复核后单独立项修复）。`.诡秘4.0 2` 中的 `2` 不会传入，只生成一组；`.gmsc 1d2 1d4` 的第二个参数会被忽略，请用 `1d2/1d4`。这些均未在 1.2.0 改动，详见迁移记录。
- **帮助文本**：Dice! 的 `HELP_TEXT` 仍写 `v1.1.0` 并提到 `.gmsn` 等；这是原有文本，未因 1.2.0 改动。OlivOS 与 SealDice 的帮助内容也各不相同。
- **常量版本**：OlivOS 的 `gm.json` 中 `gm.requirePlugin.minVersion` 保持 `1.1.2`，以兼容既有模板安装方式；运行时插件版本为 `1.2.0`。SealDice 的 `ext.version` 与脚本 `@version` 均为 `1.2.0`；Dice! 脚本头为 `1.2.0`，帮助常量不随之改变。

## 构建与依赖对比

| 项目 | 运行时依赖 | 开发/构建依赖 | 打包方式 |
|---|---|---|---|
| OlivOS | OlivOS、OlivaDiceCore（Python 3） | 运行插件本身无第三方 Python 包；`tools/build_olivos.py` 使用标准库 | `GuimiRulePlugin.opk` 为源码目录的确定性 zip；外层发行包同为 zip，内含 `.opk` + `gm.json` |
| SealDice | SealDice（JavaScript 环境，宿主的 `seal` API） | 无 npm 依赖、无构建步骤；测试用 Node.js 标准库 | 确定性 zip 仅含 `guimi_rule.js` |
| Dice! | Dice!（Lua 5.1+ 兼容环境） | 无 luarocks 依赖、无构建步骤；测试用 Lua/LuaJIT | 确定性 zip 仅含 `guimi_rule.lua` |

三端源码均可直接分发单文件/单目录，仓库不引入通用构建框架，也不把运行时宿主依赖复制进包。

## 对合并决策的影响

- **保留独立目录**：三端都直接依赖宿主全局对象，强行抽公共 Python/JS/Lua 库会引入新的运行时依赖和桥接层，且无法让真实宿主自动加载；因此 `platforms/<platform>/` 各自保留源码入口与版本。
- **不合并生成物**：OlivOS 的 `.opk` 与 `gm.json`、SealDice 的 `.js`、Dice! 的 `.lua` 仍有不同成员结构，不能合成一个"三合一安装包"——宿主不会识别同一包内其他平台的源代码。
- **只统一外围**：统一 `VERSION`、Release 命名、校验、测试驱动和文档；共享同一规则书静态资料。
- **后续若要对齐行为**：先以本矩阵和[验收清单](acceptance-checklist.md)逐项确认是修 Bug 还是有意差异，再在对应平台单独修改、单独记录变更；不在迁移版本中顺手改变规则结果。
