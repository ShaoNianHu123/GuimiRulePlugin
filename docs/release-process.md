# 发布流程

## 原则

- 普通提交到 `master`：只跑 CI，不自动发版。
- 发布由**统一版本标签** `v<semver>` 触发，或由维护者在 Actions 中手动触发 `Release` workflow。
- 一个版本只产生**一个 GitHub Release**，里面同时包含 OlivOS、SealDice、Dice! 三个平台的安装包；不再为各平台分别建标签或 Release。
- 三个平台的 `VERSION` 必须相同，标签必须等于 `v<version>`；版本不一致时校验直接失败。
- 发布只在 `origin/master` 或 `origin/main` 的历史上创建，不覆盖已有同名标签，不覆盖已存在的 Release。
- 工作流只使用仓库自带的 `GITHUB_TOKEN`，不需要 PAT 或 npm 等外部凭据。`permissions` 最小化为 `contents: read`（CI）或 `contents: write`（发布）。

## 文件与版本来源

| 平台 | 版本来源 | 会被校验的元数据 |
|---|---|---|
| OlivOS | `platforms/olivos/VERSION` | `GuimiRulePlugin/app.json` 的 `version` 与 `info`；`gm.json` 的 `gm.version`；`gm.requirePlugin.minVersion` 合法性 |
| SealDice | `platforms/sealdice/VERSION` | `guimi_rule.js` 头部 `@version` 与 `seal.ext.new(..., '版本')` |
| Dice! | `platforms/dice/VERSION` | `guimi_rule.lua` 第 2 行头部版本 |

`tools/check_versions.py` 同时要求三端版本一致、各端 `CHANGELOG.md` 存在当前版本的二级标题，并要求根 README 与平台 README 含 `v<version>` 对应的 Release 标签或下载链接。版本号不写死在工具里。

## 构建产物与发布附件

构建脚本仍各自输出到 `dist/<platform>/`；其中散开的独立文件只是中间产物，不会上传到 Release。统一打包后，`dist/release/` 只包含以下五个文件：

| 平台 | 安装包 | 压缩包内容 |
|---|---|---|
| OlivOS | `olivos.guimiruleplugin<version>.zip` | `GuimiRulePlugin.opk`、`gm.json` |
| SealDice | `sealdice.guimiruleplugin<version>.zip` | `guimi_rule.js` |
| Dice! | `dice.guimiruleplugin<version>.zip` | `guimi_rule.lua` |
| 清单 | `release-manifest.json` | 统一版本、标签、标题、源码提交，以及三个平台各自的版本、安装包名、SHA-256 和字节数（`schema: 2`） |
| 校验 | `SHA256SUMS.txt` | 三个安装包加 `release-manifest.json` 的 SHA-256（不包含自身） |

`tools/package_release.py` 从三个平台的安装包组装上述目录；`tools/verify_release_bundle.py` 校验文件集合、清单和校验和。压缩包是确定性的（固定时间戳、排序、权限位），便于比对和复现。

## 标签发布

1. 同时更新三个平台的 `VERSION`、运行时版本元数据与 `CHANGELOG.md` 当前版本小节。
2. 本地校验并构建：

   ```bash
   python tools/check_versions.py
   python -m unittest discover -s platforms/olivos/tests -p "test_*.py"
   node platforms/sealdice/tests/plugin.test.js
   lua5.4 platforms/dice/tests/test_guimi.lua
   python -m unittest discover -s tests -p "test_*.py"
   ```

   （没有 Lua 时可只运行当前环境可用的检查，但不要声称跑过缺失的运行器。）
3. 提交并推送 `master`，等待 CI 通过。真实宿主验收（至少覆盖本次变更相关项目）在归档旧仓库前完成，不把离线测试或 CI 通过当作宿主验收结果。
4. 打标签并推送，例如：

   ```bash
   git tag -a v1.2.0 -m "v1.2.0"
   git push origin v1.2.0
   ```

   `Release` workflow 会由标签推送触发，重新校验 `VERSION` 与元数据，构建三端，组装并校验统一目录，生成 `v1.2.0` 的 Release 和五个附件。
5. 若标签已存在且指向不同提交，工具会直接失败；同名标签不会被移动或强推。

`push` 事件只接受形如 `refs/tags/v<semver>` 的标签；`master` 分支推送、旧的平台前缀标签（如 `olivos-v1.2.0`）不会触发发布。

## 手动触发（workflow_dispatch）

在 Actions → `Release` → Run workflow 中只有 `dry_run` 一个输入：

| 输入 | 说明 |
|---|---|
| `dry_run` | 布尔，默认 `true`：仅构建、验证并上传 workflow artifact，不创建标签或 Release；设为 `false` 才真正发布 |

真实发布时，workflow 先用工作流令牌创建缺失的 `v<version>` 标签（已存在且指向当前提交则复用；指向其他提交则失败），再创建唯一的 Release 并设为 Latest。不会使用标签事件递归触发另一个工作流。发布任务只有一个，不存在平台矩阵同时改标签的竞争。

## 回滚与撤销

- **发布前**：任何校验失败都会终止在构建/验证阶段，不创建标签和 Release。
- **发布后发现问题**：优先发一个修正版本（如 `1.2.1`）并在三个平台 `CHANGELOG.md` 记录；不要移动已发布标签。
- **下架**：在 GitHub 删除该 Release，并在根 `CHANGELOG.md` 说明；保留标签审计记录。
- **回退代码**：使用 `git revert <commit>` 产生新的可审计提交，不重写 `master` 历史，不影响旧仓库的保留标签。

## 哪些情况需要改工作流

| 变更 | 需要同步修改 |
|---|---|
| 新增平台 | `tools/common.py` 的平台表、`tests/test_release_tools.py` 的清单、各构建脚本、`package_release.py` 的组装逻辑、文档 |
| 改发行包命名 | `tools/common.py`、根 README 与平台 README、测试 |
| 改安装步骤 | `tools/release_notes.py` 的 `INSTALL_STEPS` 与对应平台 README |
| 改统一清单格式 | `tools/package_release.py`、`tools/verify_release_bundle.py`、`tests/test_release_tools.py` |
| 改版本元数据位置 | `tools/check_versions.py`、平台构建脚本、本文档 |

发布功能本身是标准库 Python 和 shell 步骤，不引入第三方 action 之外的构建框架。
