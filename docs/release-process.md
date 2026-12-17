# 发布流程

## 原则

- 普通提交到 `master`：只跑 CI，不自动发版。
- 发布由**带平台前缀的标签**触发，或由维护者在 Actions 中手动触发 `Release` workflow。
- 每个平台独立构建、独立发版；需要三端同版时，同时更新三个平台版本并分别打三个标签。
- 发布只在 `origin/master` 或 `origin/main` 的历史上创建，标签必须指向 `VERSION` 对应的版本；不覆盖已有同名标签，不覆盖已存在的 Release。
- 工作流只使用仓库自带的 `GITHUB_TOKEN`，不需要 PAT 或 npm 等外部凭据。`permissions` 最小化为 `contents: read`（CI）或 `contents: write`（发布）。

## 文件与版本来源

| 平台 | 版本来源 | 清理后会被校验的元数据 |
|---|---|---|
| OlivOS | `platforms/olivos/VERSION` | `GuimiRulePlugin/app.json` 的 `version` 与 `info`；`gm.json` 的 `gm.version`；`gm.requirePlugin.minVersion` 合法性 |
| SealDice | `platforms/sealdice/VERSION` | `guimi_rule.js` 头部 `@version` 与 `seal.ext.new(..., '版本')` |
| Dice! | `platforms/dice/VERSION` | `guimi_rule.lua` 第 2 行头部版本 |

`tools/check_versions.py` 同时要求 `CHANGELOG.md` 存在当前版本的二级标题，并要求根 README 与平台 README 含对应的 Release 标签链接。版本号不以 `1.2.0` 写死在工具里。

## 发布附件命名

每个平台的发行目录 `dist/<platform>/` 包含：

| 平台 | 压缩包 | 独立文件 |
|---|---|---|
| `olivos` | `olivos.guimiruleplugin<version>.zip`（内含 `GuimiRulePlugin.opk` 和 `gm.json`） | `GuimiRulePlugin.opk`、`gm.json` |
| `sealdice` | `sealdice.guimiruleplugin<version>.zip`（内含 `guimi_rule.js`） | `guimi_rule.js` |
| `dice` | `dice.guimiruleplugin<version>.zip`（内含 `guimi_rule.lua`） | `guimi_rule.lua` |

每个发行目录还生成：

- `release-manifest.json`：`schema`、平台、显示名、版本、标签、标题、源码提交，以及每个附件的 SHA-256 和字节数；
- `SHA256SUMS.txt`：上述附件加 manifest 的哈希（不包含自身）。

压缩包是确定性的（固定时间戳、排序、权限位），便于比对和复现；旧发行包不会被覆盖，除非人工删除后重发。

## 标签发布

1. 更新目标平台的 `VERSION`、运行时版本元数据、`CHANGELOG.md` 当前版本小节。
2. 本地校验并构建：

   ```bash
   python tools/check_versions.py
   python -m unittest discover -s platforms/olivos/tests -p "test_*.py"
   node platforms/sealdice/tests/plugin.test.js
   lua5.4 platforms/dice/tests/test_guimi.lua
   python -m unittest discover -s tests -p "test_*.py"
   ```

   （没有 Lua 时可只运行当前环境可用的检查，但不要声称跑过缺失的运行器。）
3. 提交并推送 `master`，等待 CI 通过。标签发布先生成可安装的 Release 产物；真实宿主验收（至少覆盖本次变更相关项目）在归档旧仓库前完成，不把离线测试或 CI 通过当作宿主验收结果。
4. 打带注释或轻量标签并推送，例如：

   ```bash
   git tag -a sealdice-v1.2.0 -m "SealDice v1.2.0"
   git push origin sealdice-v1.2.0
   ```

   `Release` workflow 会由标签推送触发，重新校验 `VERSION` 与元数据，构建该平台、生成 notes、附件、manifest 和校验文件，创建 GitHub Release。
5. 若标签已存在且指向不同提交，工具会直接失败；同名标签不会被移动或强推。

`push` 事件只接受形如 `refs/tags/<platform>-v<semver>` 的标签；`master` 分支推送不会进入发布任务。标签必须等于由该平台 `VERSION` 推导出的完整标签。

GitHub 只允许一个 Release 带 `Latest` 徽标。本仓库把 `Latest` 分配给作为主线运行时的 OlivOS 发布；SealDice 和 Dice! 仍各自独立发布，但不会抢占该徽标，用户应从根 README 的平台表或精确标签进入。

## 手动触发（workflow_dispatch）

在 Actions → `Release` → Run workflow 中提供：

| 输入 | 取值 | 说明 |
|---|---|---|
| `platforms` | `all` / `olivos` / `sealdice` / `dice` | 选择平台 |
| `dry_run` | 布尔，默认 `true` | 仅构建、验证并上传 workflow artifact，不创建标签或 Release；设为 `false` 才真正发布 |

真实发布时，workflow 用工作流令牌依次创建缺失的标签（已存在且指向当前提交则复用；指向其他提交则失败），再创建对应 Release。不会使用标签事件递归触发另一个工作流。`all` 会逐平台串行执行，避免同时修改 tags 时互相干扰。

## 回滚与撤销

- **发布前**：任何校验失败都会终止在构建/验证阶段，不创建标签和 Release。
- **发布后发现问题**：优先发一个修正版本（如 `1.2.1`）并在平台 `CHANGELOG.md` 记录；不要移动已发布标签。确需下架时，在 GitHub Release 中标记或删除该 Release、保留标签审计记录，并在根 `CHANGELOG.md` 说明。
- **回退代码**：使用 `git revert <commit>` 产生新的可审计提交，不重写 `master` 历史，不影响旧仓库的保留标签。

## 哪些情况需要改工作流

| 变更 | 需要同步修改 |
|---|---|
| 新增平台 | `tools/common.py` 的平台表、`tests/test_release_tools.py` 的清单、workflow 触发前缀/输入选项、文档 |
| 改发行包命名 | `tools/common.py`、`release_notes.py` 安装步骤、根 README 与平台 README、测试 |
| 改安装步骤 | `tools/release_notes.py` 的 `INSTALL_STEPS` 与对应平台 README |
| 改版本元数据位置 | `tools/check_versions.py`、平台构建脚本、本文档 |

发布功能本身是标准库 Python 和 shell 步骤，不引入第三方 action 之外的构建框架。
