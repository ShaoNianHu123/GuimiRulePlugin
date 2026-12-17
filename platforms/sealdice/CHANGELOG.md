# SealDice 版更新日志

本文件自统一仓库的 1.2.0 起维护。迁移前版本（至 v1.0.1）的历史记录和 Release 在旧仓库 [GuimiRulePlugin-Seal](https://github.com/ShaoNianHu123/GuimiRulePlugin-Seal) 保留，原提交历史也已导入本仓库 `platforms/sealdice/` 子树。

## [1.2.0] - 2026-12-17

### 变更

- 脚本及说明迁入统一仓库 `platforms/sealdice/`，保留原 Git 提交历史。
- 版本统一为 `1.2.0`：更新脚本头部 `@version`、`@timestamp`、`@homepageURL`，以及 `seal.ext.new` 中的版本。
- 新增 `VERSION`、统一安装说明、离线 Node.js 回归测试、确定性单文件/zip 构建和发布工具。
- 文档更正：README 将可配置字符串模板数量从旧的"20 个"更正为源码实际的 **27 个**；这是文档修正，运行逻辑未变。

### 兼容性说明

- 对应迁移前逻辑基线：**v1.0.1**。
- 除版本/脚本元数据、目录、文档与构建/发布设施外，JavaScript 业务逻辑、27 个模板键及默认文本、变量读写（含 `.gmsc` 写回 `$m理智`、`.gmri`/`.gminit` 使用 `$g先攻列表`、`.gmst` 自动补血量上限）保持迁移前行为。
- 海豹版独有的理智 `≤4` 失控征兆提示等与另外两端的差异不在本版修复；见 `docs/compatibility-matrix.md`。
