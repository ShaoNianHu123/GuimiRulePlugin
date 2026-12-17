# OlivOS 版更新日志

本文件自统一仓库的 1.2.0 起维护。更早版本（至 v1.1.2）的历史记录和 Release 在旧仓库 [GuimiRulePlugin](https://github.com/ShaoNianHu123/GuimiRulePlugin) 保留。

## [1.2.0] - 2026-12-17

### 变更

- 插件源码、`gm.json` 和说明文档迁入统一仓库 `platforms/olivos/`。
- 运行时版本统一为 `1.2.0`：更新 `app.json` 的 `version` 和 `info` 字符串，以及 `gm.json` 的 `gm.version`。
- 新增 `VERSION`、统一安装说明、离线回归测试和确定性打包/发布工具。

### 兼容性说明

- 对应迁移前逻辑基线：**v1.1.2**。
- 仅调整版本元数据、目录、文档和构建/发布设施；Python 业务逻辑、模板公式、属性/技能数据、命令集合没有改变。
- `gm.json` 中的 `gm.requirePlugin.minVersion` 保持 `1.1.2`，不提高旧模板安装门槛。
- 与 SealDice、Dice! 版既有的行为差异不在本版修复；见 `docs/compatibility-matrix.md`。
