# 诡秘之主 D20 跑团规则插件 · OlivOS（Python）版

当前统一版本：**1.2.0**。发布页：[olivos-v1.2.0](https://github.com/ShaoNianHu123/GuimiRulePlugin/releases/tag/olivos-v1.2.0)。

> **⚠️ 声明**：本插件由 **AI 辅助编程** 完成，使用 [olivos-plugin-developer](https://github.com/Desom-fu/OlivOS-Plugin-Skill) skill 开发，用于 **OlivOS** 框架。  
> AI 不保证代码零缺陷，使用前请自行测试。

本目录是 San 狐（ShaoNianHu123）原生 OlivOS/Python 实现的维护位置。1.2.0 是迁入统一仓库后的版本；对应迁移前逻辑基线为 v1.1.2，本版未改业务逻辑。历史版本和原 Releases 在 [GuimiRulePlugin](https://github.com/ShaoNianHu123/GuimiRulePlugin) 仓库保留。

## 功能

| 指令 | 说明 | 示例 |
|------|------|------|
| `.诡秘 [数量]` | 随机生成人物属性（2d3，范围 2~6） | `.诡秘` `.诡秘5` |
| `.诡秘4.0 [数量]` | 使用 4.0 预览属性表生成 | `.诡秘4.0` |
| `.gm <技能/属性>` | D20 技能/属性检定（`rd20 + 属性 + 技能加值`） | `.gm力量` `.gm格斗` `.gm手枪` |
| `.gm 优势 <目标>` / `.gm 劣势 <目标>` | 奖励投（双骰取高）/ 惩罚投（双骰取低） | `.gm 优势 力量` |
| `.gmb <目标>` / `.gmp <目标>` | 奖励投 / 惩罚投的独立命令形式 | `.gmb力量` `.gmp格斗` |
| `.gmsc [成功损/失败损]` | 理智检定（`rd20 ≤ san = 成功`） | `.gmsc` `.gmsc 1d2/1d4` |
| `.gmri` | 先攻检定（`1d20 + 敏捷`），并写入 ODC 先攻相关设置 | `.gmri` |
| `.gm help` / `.诡秘 help` | 查看帮助 | `.gm help` |

- 属性含 **3.5 版**（8 项）和 **4.0 预览版**（9 项）两套；支持 50+ 技能自动匹配关联属性。
- 支持手写加值/减值、绝对指定（如 `.gm力量5`）和改判关联属性（如 `.gm驯兽/教育`）。
- 大成功（`rd20=20`）/ 大失败（`rd20=1`）判定；技能等级加值：未受训 -4、受训 +2、熟练 +4、进阶 +5、精通 +6、博学 +7、大师 +8。
- SC 检定含理智变化与半疯 / 真疯 / 失控阈值警告；**OlivOS 版不会把新理智写回人物卡**，只输出结果。
- 没有 `.gmst`、`.gminit`、`.gmsn` 命令；属性/理智在 ODC 人物卡中维护，先攻列表由 ODC 管理。与另外两端的差异见[三平台差异矩阵](../../docs/compatibility-matrix.md)。

## 安装

### 前置依赖

- [OlivOS](https://github.com/OlivOS-Team/OlivOS) ≥ 0.11.x
- [OlivaDiceCore](https://github.com/OlivOS-Team/OlivaDiceCore)

### 部署步骤

从 [olivos-v1.2.0 发布页](https://github.com/ShaoNianHu123/GuimiRulePlugin/releases/tag/olivos-v1.2.0) 下载 `olivos.guimiruleplugin1.2.0.zip`（也可分别下载独立文件），解压后：

| 文件 | 安装方式 | 说明 |
|------|---------|------|
| `GuimiRulePlugin.opk` | 放入 OlivOS `plugin/` | 插件本体（内含 `app.json`、Python 模块） |
| `gm.json` | 放入 ODC `unity/extend/template/`（以实际 ODC 模板目录为准） | ODC 人物卡模板 |

发布附件的 `SHA256SUMS.txt` 和 `release-manifest.json` 可用于校验文件；GitHub 自动生成的 Source code 压缩包不是安装包。

### 快速上手

```text
.st temp gm             ← 切换人物卡模板
.st rule gm             ← 切换 GM 人物卡规则
.set temp gm            ← 按群/频道切换诡秘房规（具体以 ODC 配置为准）
.诡秘                   ← 生成属性
.gm力量                 ← D20 属性检定
.gmsc 1d2/1d4           ← 理智检定
```

## 开发与测试

源码位于 `platforms/olivos/GuimiRulePlugin/`，`app.json` 的 `namespace` 为 `GuimiRulePlugin`。运行时版本来自 `platforms/olivos/VERSION`，并同步到 `app.json` 的 `version`/`info` 与 `gm.json` 的 `gm.version`；`gm.requirePlugin.minVersion` 保持 `1.1.2`。

在仓库根目录：

```bash
python -m unittest discover -s platforms/olivos/tests -p "test_*.py"
python tools/build_olivos.py
python tools/package_release.py --platform olivos --commit HEAD
```

`olivos.guimiruleplugin<version>.zip` 内含 `GuimiRulePlugin.opk` 和 `gm.json`；`.opk` 是目录源码的确定性 zip。`dist/` 不入库。完整发布步骤见[发布流程](../../docs/release-process.md)，迁移边界见[迁移记录](../../docs/migration-notes.md)。
