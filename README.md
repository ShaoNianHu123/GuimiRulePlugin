# 诡秘之主 D20 规则 —— Dice! 移植版

> 原 [OlivOS GuimiRulePlugin v1.0.1](https://github.com/ShaoNianHu123/GuimiRulePlugin) 的 **Dice! Lua 移植版**。
> 适用于[ [Dice!](https://github.com/Dice-Developer-Team/DiceV2) ≥ 2.6.4(build612)](https://github.com/Dice-Developer-Team/Dice)。

**支持特性：**
- 手动加值 `.gm力量+2` / 绝对指定 `.gm力量5`
- 改判属性 `.gm驯兽/教育`
- 无限累加 `.gm格斗+2+3+4`
- 50+ 技能自动匹配关联属性
- 大成功 (rd20=20) / 大失败 (rd20=1)
- SC 半疯/真疯/失控阈值警告
- 序列 & 消化度系统（`.gm 刷新` 自动计算生命/灵性/理智）
- 位格与神性补正（序列推导位格，神性补正倍增血灵防）
- 衍生属性自动写入：物理防御/意志防御/身体强度/灵体强度/移动力

---
## 更新日志

### v1.0.1 — 位格与神性补正系统
- ✨ 位格自动推导：序列 → 位格（低序列/中序列/圣者/天使/天使之王/真神）
- ✨ 神性补正：圣者×2 / 天使×4 / 天使之王×6 / 真神×8，倍增血量/灵性/移动力，叠加防御
- ✨ 新增衍生属性：物理防御 / 意志防御 / 身体强度 / 灵体强度 / 移动力（刷新时自动写入）
- ✨ `.gm 刷新` 输出扩展：展示全部衍生属性 + 位格信息
- 🚫 `.gm` 拒绝衍生属性检定（血量/灵性/防御等），引导使用正确的技能/属性名
- 🔧 SC 理智检定后自动写回卡片理智值
- 🔧 支持 `.st 位格3.5` 手动覆盖位格推导（如天使之王）

### v1.0.0 — Dice! 移植版
- 从 OlivOS GuimiRulePlugin v1.0.0 完整移植到 Dice! Lua
- 属性生成 / D20检定 / SC理智检定 / 先攻检定 / 序列刷新
- 50+ 技能自动匹配关联属性
- 大成功/大失败判定 / SC疯狂阈值警告

---

## 安装

把 `guimi_rule.lua` 放入 Dice! 的 **`plugin/`** 目录，重启 Dice! 即可。

```
[DiceData]
  └── plugin/
       └── guimi_rule.lua   ← 就这一个文件
```

---

## 数据录入

Dice! 原生支持 `.st` 录入角色卡（和 ODC 一样），无需额外指令：

```
.pc new 克莱恩          ← 1. 新建角色卡
.pc tag 克莱恩           ← 2. 绑定到本群
.st 力量 5               ← 3. 录入属性
.st 格斗 2               ← 4. 录入技能等级（0~6）
.st 序列 9
.st 消化 12
.gm 格斗                 ← 5. 开始检定！
```

> `.st` 数据自动存入 Dice! 角色卡，`.gm` 通过 `getPlayerCardAttr` 直接读取。



## 与原 OlivOS 版的差异

| 方面 | OlivOS 版 | Dice! 版 |
|------|----------|---------|
| 语言 | Python | Lua |
| 人物卡 | ODC pcCard 系统 | Dice! 原生角色卡 (getPlayerCardAttr) |
| 模板 | gm.json mapping 自动计算 | 手动 `.gm 刷新` 触发 |
| 回复模板 | msgCustom GUI 实时编辑 | Lua 顶部配置变量（手动改） |
| 群开关 | ODC 群/频道权限检测 | 依赖 Dice! 自身的权限系统 |
| 先攻列表 | ODC groupInitList | 群配置简易存储；也可用 Dice! 原生 `.ri` |
