# 诡秘之主 D20 跑团规则插件

**三平台统一维护仓库 · 当前版本 1.2.0**

这里统一维护「诡秘之主 D20 跑团规则插件」的三个平台版本：**OlivOS（Python）**、**SealDice（JavaScript）**、**Dice!（Lua）**。三个平台都是独立的运行时插件，但共享同一套规则定位、规则书资料、文档、构建脚本和发布约定，不再需要到三个仓库分别找安装包和更新记录。

> 1.2.0 是三个平台第一次统一的版本号。本次发布只做了单仓库迁移、版本元数据统一、打包与发布流程，**没有合并或重写运行时逻辑**，也没有顺手修复平台差异。三端"作用相同"的业务范围成立，但行为并不逐字等价；请以[三平台兼容性与差异矩阵](docs/compatibility-matrix.md)为准。

> 验收状态：维护者已于 2026-12-17 在真实宿主环境完成测试并确认通过；旧移植仓库 `GuimiRulePlugin-Seal`、`GuimiRulePlugin-Dice` 随之归档为只读，详见[验收清单](docs/acceptance-checklist.md)与[迁移记录](docs/migration-notes.md)。

## 下载

| 平台 | 当前版本 | 发布入口 | 推荐下载 | 说明 |
|---|---|---|---|---|
| OlivOS / Python | 1.2.0 | [olivos-v1.2.0](https://github.com/ShaoNianHu123/GuimiRulePlugin/releases/tag/olivos-v1.2.0) | `olivos.guimiruleplugin1.2.0.zip` | 内含 `GuimiRulePlugin.opk` 与 `gm.json`；依赖 OlivaDiceCore |
| SealDice / JavaScript | 1.2.0 | [sealdice-v1.2.0](https://github.com/ShaoNianHu123/GuimiRulePlugin/releases/tag/sealdice-v1.2.0) | `sealdice.guimiruleplugin1.2.0.zip` | 解压得到 `guimi_rule.js`，放入 `data/plugin/` |
| Dice! / Lua | 1.2.0 | [dice-v1.2.0](https://github.com/ShaoNianHu123/GuimiRulePlugin/releases/tag/dice-v1.2.0) | `dice.guimiruleplugin1.2.0.zip` | 解压得到 `guimi_rule.lua`，放入 `plugin/` |

**下载提示**

- GitHub Release 页面自动附带的 `Source code (zip)` / `Source code (tar.gz)` 是源码归档，**不是**可直接安装的插件包。
- 每个平台 Release 还提供未压缩的独立文件、`SHA256SUMS.txt` 和 `release-manifest.json`，可按需下载并校验。
- OlivOS 的 `gm.json` 只有在放入 OlivaDiceCore 的人物卡模板目录后才会被识别；具体位置以你的 ODC 配置为准。
- GitHub 只有一个 `Latest` 徽标，本仓库把它分配给作为主线运行时的 OlivOS；选择其他平台请使用上表的精确标签链接，不要只看 `Latest`。

三端安装步骤分别见 [OlivOS 说明](platforms/olivos/README.md)、[SealDice 说明](platforms/sealdice/README.md)、[Dice! 说明](platforms/dice/README.md)。

## 三个平台的关系

三端面向同名规则书，提供同一类能力：属性生成（3.5 版 / 4.0 预览版）、D20 属性与技能检定、奖励/惩罚投、理智检定、先攻相关命令、技能关联属性、手动加值/绝对指定/改判属性、技能等级加值和疯狂阈值提示。

但它们**不是一套代码在三端自动运行**：

1. 运行时和语言不同：OlivOS 是 Python 插件，SealDice 是 JavaScript 扩展，Dice! 是 Lua 插件。三端没有可用于真实宿主的公共插件 API。
2. 状态归属不同：OlivOS 读写 OlivaDiceCore 的 `pcCard`；SealDice 读写自身变量并可用 `seal.format`；Dice! 读写原生角色卡与群配置。
3. 同一操作在部分平台上有意或历史性地不同。例如 `.gmsc` 在海豹版会写回理智并多一个"失控征兆"阈值，OlivOS 与 Dice! 版不回写理智；海豹版另有 `.gmst`，Dice! 版另有 `.gmsn`。
4. 命令别名、帮助文本、技能别名和错误处理在细节上也有差异。完整清单和逐项证据见[三平台兼容性与差异矩阵](docs/compatibility-matrix.md)。

因此本仓库的统一方式是：**共享文档、规则书、测试约定、构建与发布流程；各平台保留自己的入口和适配实现**。由于平台 API 隔离且行为并不等价，当前阶段不做共享运行时库的抽取，以免以"去重"为名改变任一平台的行为。

## 仓库结构

```text
.
├── platforms/
│   ├── olivos/        # OlivOS/Python 插件源码、gm.json、版本与安装说明
│   ├── sealdice/      # SealDice/JavaScript 单文件插件、版本与安装说明
│   └── dice/          # Dice!/Lua 单文件插件、版本与安装说明
├── docs/
│   ├── compatibility-matrix.md   # 三端功能与行为差异
│   ├── migration-notes.md        # 三库合一迁移记录与取舍
│   ├── release-process.md        # 构建、发布、回滚流程
│   ├── acceptance-checklist.md   # 真实宿主验收清单
│   └── rulebook/                 # 三个平台共用的一份规则书
├── tools/             # 版本校验、打包、发布清单/笔记生成、规则书提取
├── tests/             # 发布/构建工具的 Python 测试（三端运行逻辑测试在 platforms/*/tests/）
└── .github/workflows/ # CI 与按平台标签发布
```

各平台目录内：

- `VERSION`：该平台当前版本号的唯一来源；
- `CHANGELOG.md`：从 1.2.0 起在本仓库维护的更新日志（更早历史保留在原仓库标签与旧仓库的 README 中）；
- `README.md`：安装、命令、平台差异与开发说明；
- 平台运行时源码：OlivOS 在 `GuimiRulePlugin/` 子目录，SealDice 为 `guimi_rule.js`，Dice! 为 `guimi_rule.lua`。

## 本地校验与构建

在仓库根目录执行（需要 Python 3.9+；SealDice 测试需要 Node.js；Dice! 测试在 CI 使用 Lua 5.4，本地另用嵌入式 Lua 5.5 通过，真实宿主以 Dice! 自身运行时为准）：

```bash
python tools/check_versions.py
python -m unittest discover -s platforms/olivos/tests -p "test_*.py"
node platforms/sealdice/tests/plugin.test.js
lua5.4 platforms/dice/tests/test_guimi.lua
# 构建、版本与发布工具
python -m unittest discover -s tests -p "test_*.py"

python tools/build_olivos.py
python tools/build_sealdice.py
python tools/build_dice.py

python tools/package_release.py --platform olivos --commit HEAD
python tools/package_release.py --platform sealdice --commit HEAD
python tools/package_release.py --platform dice --commit HEAD
python tools/verify_release_bundle.py --platform olivos
python tools/verify_release_bundle.py --platform sealdice
python tools/verify_release_bundle.py --platform dice
```

构建产物写入被 git 忽略的 `dist/<platform>/`，不提交进仓库。CI 在 Linux 上执行同样的检查；发布由带平台前缀的标签或手动 workflow 触发，详见[发布流程](docs/release-process.md)。

## 版本与发布约定

- 每个平台独立使用 SemVer；需要三端一起发版时，先同时更新三个 `VERSION`、对应平台元数据和 `CHANGELOG.md`。
- 标签格式为 `<platform>-v<version>`：`olivos-v1.2.0`、`sealdice-v1.2.0`、`dice-v1.2.0`。普通提交到 `master` 只跑 CI，不会自动发版。
- Release 附件使用 ASCII 平台前缀命名，例如 `olivos.guimiruleplugin1.2.0.zip`、`sealdice.guimiruleplugin1.2.0.zip`、`dice.guimiruleplugin1.2.0.zip`。
- 旧仓库 [`GuimiRulePlugin-Seal`](https://github.com/ShaoNianHu123/GuimiRulePlugin-Seal)、[`GuimiRulePlugin-Dice`](https://github.com/ShaoNianHu123/GuimiRulePlugin-Dice) 已在 1.2.0 完成后于 2026-12-17 归档为只读，首页保留迁移指引；既有标签、Releases 和提交历史保留作历史记录。迁移与归档状态见[迁移记录](docs/migration-notes.md)。

## 许可与来源

插件脚本按其原有 MIT 许可发布；规则书及其文本版权归原作者与相关权利人所有，本仓库仅做三份相同副本的合并存放，不改变其授权状态。各平台作者与移植来源见各平台 README 和[迁移记录](docs/migration-notes.md)。
