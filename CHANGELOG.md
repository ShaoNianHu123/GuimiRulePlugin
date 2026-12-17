# 更新日志

本文件记录三平台统一维护仓库的版本。各平台的详细变更在对应 `platforms/<name>/CHANGELOG.md`；已归档的 SealDice、Dice! 旧仓库继续保留各自的历史标签和 Releases。

## [1.2.0] - 2026-12-17

### 变更

- 将 OlivOS、SealDice、Dice! 三个插件项目迁入同一仓库，分别置于 `platforms/olivos`、`platforms/sealdice`、`platforms/dice`；SealDice 与 Dice! 保留原有 Git 提交历史。
- 统一三个平台的版本号为 `1.2.0`：新增各平台 `VERSION`，并同步 OlivOS 的 `app.json`、`gm.json`，SealDice 的脚本头与 `seal.ext.new` 版本，Dice! 的脚本头版本。
- 首次建立统一的 CI、三端统一版本标签发布流程、离线行为回归测试。每个版本只创建一个 Release，同时包含 OlivOS、SealDice、Dice! 三个安装包，以及统一清单和 SHA-256 校验文件。
- 合并发行页：三个平台原有的 1.2.0 平台前缀 Release 和历史版本 Release 已清理，统一版本的安装包只发布在 `v1.2.0` Release；各端历史变更继续保留在 CHANGELOG，归档旧仓库的历史 Releases 不动。
- 三个平台共用一份规则书资料，放在 `docs/rulebook/`；OlivOS 的 `gm.json` 仍与插件包一起发布。

### 兼容性说明

- 本版目标为**不改变三个平台原有业务逻辑**；没有合并三端实现为共享运行时库，也没有修复既有平台差异或已知显示遗留。
- 1.2.0 对应迁移前基线：OlivOS `v1.1.2`、SealDice `v1.0.1`、Dice! `v1.1.3`。除版本元数据、目录位置、文档与构建/发布设施外，运行时逻辑应保持一致。
- 行为差异与验证方式见 `docs/compatibility-matrix.md`、`docs/migration-notes.md`、`docs/acceptance-checklist.md`。

## [未发布]

- 后续平台修复与功能变更按[发布流程](docs/release-process.md)在对应平台 `CHANGELOG.md` 记录；三端版本一致后，以同一个 `v<version>` 标签和 Release 交付。
