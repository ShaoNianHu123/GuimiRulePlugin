# 三库合一迁移记录

## 范围与基线

本次迁移把三个独立项目放入统一仓库，同时统一版本号为 `1.2.0`。

| 平台 | 迁移前位置 | 迁移前版本 | 迁移前 Git 基线 | 迁移后位置 |
|---|---|---|---|---|
| OlivOS | 工作区 `诡秘规则插件 琉璃版`（本地副本当时没有 `.git`） | v1.1.2 | GitHub `ShaoNianHu123/GuimiRulePlugin` 的 `master`（本地导入前 `7733f99`） | `platforms/olivos/` |
| SealDice | `诡秘规则插件 琉璃版 （海豹移植）`，`ShaoNianHu123/GuimiRulePlugin-Seal` | v1.0.1 | `master` `2bd8ec1` | `platforms/sealdice/` |
| Dice! | `诡秘规则插件 琉璃版（移植）`，`ShaoNianHu123/GuimiRulePlugin-Dice` | v1.1.3 | `master` `74fe789` | `platforms/dice/` |

迁移以现有的 `ShaoNianHu123/GuimiRulePlugin` 为主仓库；另两个仓库的提交历史通过 `git subtree` 导入到 `platforms/sealdice`、`platforms/dice`，不是复制后拼接。旧的三个本地文件夹保留不删。

## 迁入与未迁入

### 迁入

- OlivOS：插件源码目录 `GuimiRulePlugin/`、`gm.json`、`README.md`、`.gitignore` 中的必要规则。
- SealDice：`guimi_rule.js`、`README.md`。
- Dice!：`guimi_rule.lua`、`README.md`。
- 规则书：三个项目中的规则书文件逐字节相同，去重后只在 `docs/rulebook/` 保留一份；使用方式见该目录 `README.md`。
- 发布/构建工具放到根 `tools/`，其测试放到根 `tests/`；三端运行逻辑回归测试放到各平台 `platforms/<platform>/tests/`；说明文档放到根 `README.md`、`docs/`、各平台 `README.md` 与 `CHANGELOG.md`。

### 未迁入（保持忽略）

- `.reasonix/` 对话/附件缓存，属于本地工作记录，不是插件发行内容。
- `__pycache__/`、`*.pyc`、`*.pyo`、`_temp_opk/` 等生成缓存。
- 旧仓库已有的 `.opk`、`.zip` 等构建产物，以及 `node_modules/`。
- 旧 Dice! 仓库的 `_extract_rulebook.py` 不再作为插件运行时文件保留；其"仅依赖 Python 标准库、从 Docx 提取文本"的用途由 `tools/rulebook-extract/extract_docx.py` 参数化重写（输入/输出可指定），不参与插件发行包。
- 旧仓库分支/标签不原样复制到新仓库，避免和统一版本标签混淆；旧仓库本身继续保留这些历史。

## 1.2.0 的版本改动边界

为了使三端在同一次发布中以 `1.2.0` 交付，仅修改了以下版本元数据（详见平台 `CHANGELOG.md`）：

- OlivOS：`app.json` 的 `version` 与 `info` 字符串中的版本；`gm.json` 的 `gm.version`。`requirePlugin.minVersion` 保持 `1.1.2`，避免无谓改变旧模板的兼容声明。
- SealDice：脚本头部 `@version`、`@timestamp`、`@homepageURL`，以及 `seal.ext.new` 的版本字面量。
- Dice!：脚本头部注释的版本号。`HELP_TEXT` 内的旧版本号和指令说明未改；这是既有显示文本，不属于本次版本元数据同步范围。
- 三个平台的运行逻辑没有重构、合并或"顺手修复"；测试断言的业务输出以迁移前实现为准。

> 说明：`gm.json` 中的 `gm.version` 是模板/规则数据版本；插件加载时以 `app.json` 的代码版本为准。本次仅同步这两个字段的版本号，不改模板公式、属性或技能数据。

## 历史保留

- 新仓库 `master` 上，SealDice 与 Dice! 的原提交历史位于各自 `platforms/*` 子树；后续移动/改版本会产生新的提交，不重写已导入历史。
- 归档的 `GuimiRulePlugin-Seal`、`GuimiRulePlugin-Dice` 两个旧仓库的 Releases、标签和提交保留。它们在 1.2.0 发布并完成真实宿主验收后，已于 2026-12-17 由维护者手动归档为只读，首页保留迁移指引。
- 统一仓库的发行使用唯一版本标签 `v<version>`（如 `v1.2.0`）和同名 Release，三端安装包在同一个 Release 中发布。迁移初期试用过的 `olivos-v1.2.0`、`sealdice-v1.2.0`、`dice-v1.2.0` 平台前缀标签及对应 Release 已合并清理，不再触发发布。

## 验收与归档

- 2026-12-17：维护者反馈已在真实宿主环境完成测试，未发现迁移相关问题，并据此确认通过验收。
- 同日将 `ShaoNianHu123/GuimiRulePlugin-Seal` 与 `ShaoNianHu123/GuimiRulePlugin-Dice` 归档为只读（GitHub `archived: true`）；两个仓库的 README 首页均保留指向主仓库、对应平台目录和主仓库统一 `v1.2.0` Release 的迁移指引。
- 归档只停止旧仓库的独立开发，未删除仓库、标签、Release 或历史提交；主仓库 `ShaoNianHu123/GuimiRulePlugin` 继续正常维护。
- 本记录只记载维护者的整体验收确认，未补造具体宿主版本、逐项测试结果或验收人信息；原验收清单保留，供后续版本继续使用。

## 构建与测试改变

- 新增纯标准库构建脚本：OlivOS 生成 `.opk` 与外层 `.zip`；SealDice/Dice! 生成单文件附件与 `.zip`。
- 新增 Python/Node/Lua 的离线行为回归测试，使用替身宿主对象固定随机序列，锁定迁移前业务输出。
- 新增跨平台版本校验、发布清单和 SHA-256 校验文件。
- 本地迁移环境有 Python 与 Node.js，没有系统 Lua/LuaJIT；Dice! 的 Lua 测试通过工作区临时安装的嵌入式 Lua 运行时（lupa 2.8，Lua 5.5）实际运行通过，未把该临时环境提交到仓库。CI 在 Ubuntu 上安装 `lua5.4` 运行同一份 Lua 测试。没有真实宿主环境时，离线测试不能替代宿主验收。

## 已知未在本次迁移处理的事项

- 三端行为/命令差异保留，逐项记录在 `docs/compatibility-matrix.md`。
- Dice! 的全角 `。` 前缀截断风险、帮助文本旧版本号、技能映射和等级边界等历史实现保留；这些不在"仅改版本元数据"的范围内。
- SealDice 的 `README.md` 旧称模板数为 20，与源码实际 `registerStringConfig` 27 项不一致；迁移后的说明按源码写为 27 项。这是文档更正，不改变运行时。
- SealDice 在宿主的按空白分参接口下，`.gm 优势 力量`、`.gminit del 名称`、`.诡秘4.0 2` 等带空格的写法存在参数丢失或走不到分支的既有问题（`.gm 优势力量` 可用；`.gminit del` 目前没有可靠的无空格替代）；这些没有在 1.2.0 修复，详见差异矩阵。
- OlivOS 的 `_parse_dice_expr` 不解析纯数字，默认成功损失 `1` 也会被当作非法表达式回退为 `1d2`；1.2.0 保留此行为，测试按实际输出锁定。
- 旧仓库的归档是验收后的单独动作，已于 2026-12-17 完成，不在本次代码迁移内由 CI 自动执行。
