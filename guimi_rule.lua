--[[
    诡秘之主 D20 规则插件 for Dice!  v1.0.2
    plugin 单文件版 —— 放入 Dice! 的 plugin/ 目录即可

    作者: 少年狐 (ShaoNianHu123)
    GitHub: https://github.com/ShaoNianHu123
    QQ: 1690676242

    从 OlivOS GuimiRulePlugin v1.0.1 移植，v1.0.2 独立修订
]]

-- ============================================================
--  自定义回复模板（用户可修改 {xxx} 占位符中的文案）
--  变量说明见每条模板上方注释
-- ============================================================

-- 属性生成标题 —— {nick}
local T_ATTR_TITLE = "<{nick}>命运的馈赠在暗处已标注好了价码："
-- 4.0 属性表脚注
local T_ATTR_V4_NOTE = "（4.0属性为测试内容，非最终版本）"

-- 奖励投标签 —— {d1} {d2} {d20}
local T_D20_TAG_ADV = "【奖励投】{d1}/{d2}→取高→{d20}"
-- 惩罚投标签 —— {d1} {d2} {d20}
local T_D20_TAG_DIS = "【惩罚投】{d1}/{d2}→取低→{d20}"
-- 手动标签
local T_D20_TAG_MANUAL = "【手动】"
-- D20 检定标题 —— {nick} {target} {tag}
local T_D20_TITLE = "<{nick}>对【{target}】进行检定：{tag}"
-- D20 检定明细行 —— {d20} {attr_display} {skill_info}
local T_D20_LINE = "rd20({d20}) + {attr_display}{skill_info}"
-- D20 结果行 —— {total}
local T_D20_RESULT = "= {total}"
-- 大成功 —— {total}
local T_D20_CRIT_SUCCESS = "『大成功！』命运的眷顾降临于你。"
-- 大失败 —— {total}
local T_D20_CRIT_FAIL = "『大失败！』命运对你露出了恶意的微笑。"

-- SC 标题 —— {nick}
local T_SC_TITLE = "<{nick}>进行理智检定："
-- SC 检定行 —— {d20} {san}
local T_SC_CHECK = "rd20({d20}) vs 理智({san})"
-- SC 成功 —— {d20} {san}
local T_SC_SUCCESS = "{d20} ≤ {san}，【理智检定成功】"
-- SC 失败 —— {d20} {san}
local T_SC_FAIL = "{d20} > {san}，【理智检定失败】"
-- SC 损失行 —— {expr} {loss}
local T_SC_LOSS = "损失理智: {expr} = {loss}"
-- SC 变化行 —— {old} {new}
local T_SC_CHANGE = "理智变化: {old} → {new}"
-- SC 失控
local T_SC_LOST = "☠ 理智归零，你已【失控】！"
-- SC 真疯
local T_SC_TRUE_MAD = "⚠⚠ 你已陷入【真疯】状态，难以沟通。"
-- SC 半疯
local T_SC_HALF_MAD = "⚠ 你已陷入【半疯】状态，获得随机疯狂倾向。"

-- 刷新-序列信息 —— {seq} {mult}
local T_REFRESH_SEQ_INFO = "序列{seq}（{mult}倍）"
-- 刷新-无序列
local T_REFRESH_NO_SEQ = "无序列"
-- 刷新-成功 —— {nick} {seq_info} {tier_info} {digest} {bonus} {hp} {mp} {san} {phys_def} {will_def} {body_str} {soul_str} {move}
local T_REFRESH_SUCCESS = "<{nick}> {seq_info}{tier_info}  消化{digest}（+{bonus}）\n血量上限→{hp}  灵性→{mp}  理智→{san}\n物理防御→{phys_def}  意志防御→{will_def}  身体强度→{body_str}  灵体强度→{soul_str}  移动力→{move}  已更新"
-- 刷新-失败 —— {error}
local T_REFRESH_FAIL = "更新失败：{error}"
-- 刷新-位格 —— {seq_raw} {tier_level} {tier_name} {divinity}
local T_REFRESH_TIER = "  位格{seq_raw}→{tier_level}（{tier_name}，神性补正+{divinity}）"

-- 先攻 —— {nick} {d20} {dex} {total}
local T_RI_CHECK = "<{nick}>先攻检定：rd20({d20}) + 敏捷({dex}) = {total}  已加入先攻列表"

-- 错误提示
local T_ERR_NO_SKILL = "请指定技能或属性名称，如 .gm力量 或 .gm格斗"
local T_ERR_PARAM = "参数错误"
local T_ERR_TOO_MANY = '"你应该去向伟大的宿命之环祈祷，这要观察的【命运】也太多了，我没这么大能耐。"'
local T_ERR_GM_NO_TARGET = "请指定技能或属性名称，如 .gm 优势 力量"
-- 排除衍生属性检定
local T_ERR_EXCLUDED = "\"{target}\" 是衍生属性或特殊字段，无法直接检定。\n请使用 .gm <技能/属性名>，如 .gm 力量 或 .gm 格斗"

-- ============================================================
--  配置数据
-- ============================================================

local MAX_GEN = 10

local ATTRS_V3 = {
    {name = "力量", var = "str"},
    {name = "体质", var = "con"},
    {name = "敏捷", var = "dex"},
    {name = "魅力", var = "app"},
    {name = "灵感", var = "int"},
    {name = "意志", var = "pow"},
    {name = "教育", var = "edu"},
    {name = "幸运", var = "luck"},
}

local ATTRS_V4 = {
    {name = "力量", var = "str"},
    {name = "体质", var = "con"},
    {name = "敏捷", var = "dex"},
    {name = "心灵", var = "lingx"},
    {name = "智力", var = "int1"},
    {name = "灵感", var = "int"},
    {name = "精神", var = "app"},
    {name = "意志", var = "pow"},
    {name = "幸运", var = "luck"},
}

-- 合并 V3+V4 全部属性名（用于判断是否为纯属性检定）
local ALL_ATTR_NAMES = {}
for _, a in ipairs(ATTRS_V3) do ALL_ATTR_NAMES[a.name] = true end
for _, a in ipairs(ATTRS_V4) do ALL_ATTR_NAMES[a.name] = true end

-- 技能 → 关联属性映射
local SKILL_ATTR_MAP = {
    -- 力量相关
    ["攀爬"] = "力量", ["跳跃"] = "力量", ["格斗"] = "力量",
    ["肉搏"] = "力量", ["刀剑"] = "力量", ["长柄武器"] = "力量",
    ["巨型武器"] = "力量", ["特种武器"] = "力量", ["投掷"] = "力量",
    ["恐吓"] = "力量", ["驯兽"] = "力量",
    -- 敏捷相关
    ["潜行"] = "敏捷", ["隐匿"] = "敏捷", ["妙手"] = "敏捷",
    ["巧手"] = "敏捷", ["偷窃"] = "敏捷", ["游泳"] = "敏捷",
    ["锁匠"] = "敏捷", ["射击"] = "敏捷", ["手枪"] = "敏捷",
    ["步枪"] = "敏捷", ["猎枪"] = "敏捷", ["机枪"] = "敏捷",
    ["弓箭"] = "敏捷", ["弩"] = "敏捷", ["闪避"] = "敏捷",
    ["驾驶"] = "敏捷", ["骑乘"] = "敏捷",
    -- 魅力相关
    ["取悦"] = "魅力", ["信誉"] = "魅力", ["欺骗"] = "魅力",
    ["说服"] = "魅力", ["挑衅"] = "魅力", ["心理学"] = "魅力",
    ["心理引导"] = "魅力", ["表演"] = "魅力", ["乔装"] = "魅力",
    -- 灵感相关
    ["聆听"] = "灵感", ["侦查"] = "灵感", ["搜索"] = "灵感",
    ["读唇"] = "灵感", ["追踪"] = "灵感", ["机械维修"] = "灵感",
    ["贸易"] = "灵感", ["厨艺"] = "灵感", ["乐理"] = "灵感",
    ["歌唱"] = "灵感", ["工艺制造"] = "灵感", ["神秘学"] = "灵感",
    ["占卜"] = "灵感", ["通灵"] = "灵感", ["星象学"] = "灵感",
    ["仪式魔法"] = "灵感", ["宗教"] = "灵感", ["非凡之物学"] = "灵感",
    ["神秘历史学"] = "灵感", ["非凡学识"] = "灵感",
    -- 教育相关
    ["图书馆使用"] = "教育", ["领航"] = "教育", ["生存"] = "教育",
    ["医学"] = "教育", ["写作"] = "教育", ["爆破"] = "教育",
    ["法律"] = "教育", ["潜水"] = "教育", ["考古"] = "教育",
    ["现实学识"] = "教育", ["化学"] = "教育", ["药学"] = "教育",
    ["社会学"] = "教育", ["植物学"] = "教育", ["农业"] = "教育",
    ["天文学"] = "教育", ["历史"] = "教育", ["工程学"] = "教育",
    ["博物学"] = "教育", ["生物学"] = "教育", ["科学"] = "教育",
    -- 语言类 (教育)
    ["鲁恩语"] = "教育", ["因蒂斯语"] = "教育", ["弗萨克语"] = "教育",
    ["高原语"] = "教育", ["伦堡语"] = "教育", ["古弗萨克语"] = "教育",
    ["都坦语"] = "教育", ["高地语"] = "教育", ["旧日语言"] = "教育",
    -- 神秘学语言 (灵感)
    ["赫密斯语"] = "灵感", ["古赫密斯语"] = "灵感", ["巨人语"] = "灵感",
    ["巨龙语"] = "灵感", ["精灵语"] = "灵感",
}

-- 属性中英文别名（含 V4 新增属性）
local ATTR_ALIASES = {
    ["力量"] = {"力量", "str", "STR"},
    ["体质"] = {"体质", "con", "CON"},
    ["敏捷"] = {"敏捷", "dex", "DEX"},
    ["魅力"] = {"魅力", "app", "APP"},
    ["灵感"] = {"灵感", "int", "INT"},
    ["意志"] = {"意志", "pow", "POW"},
    ["教育"] = {"教育", "edu", "EDU"},
    ["幸运"] = {"幸运", "luck", "LUCK"},
    ["心灵"] = {"心灵", "lingx", "LINGX"},
    ["智力"] = {"智力", "int1", "INT1"},
    ["精神"] = {"精神", "精神"},
}

-- 理智相关属性名
local SAN_NAMES = {"理智", "san", "SAN", "sanity"}

-- .gm 检定排除列表（衍生属性/特殊字段，不可直接检定）
local GM_EXCLUDED_TARGETS = {
    ["序列"] = true, ["消化"] = true, ["消化度"] = true, ["位格"] = true,
    ["理智"] = true, ["血量"] = true, ["血量上限"] = true, ["生命"] = true, ["灵性"] = true,
    ["物理防御"] = true, ["意志防御"] = true, ["身体强度"] = true, ["灵体强度"] = true, ["移动力"] = true,
    ["神性补正"] = true,
}

-- 技能等级加值 (0-based)
local SKILL_LEVELS = {
    {bonus = -4, name = "未受训"},
    {bonus =  0, name = "受训"},
    {bonus =  2, name = "熟练"},
    {bonus =  4, name = "进阶"},
    {bonus =  6, name = "精通"},
    {bonus =  8, name = "博学"},
    {bonus = 10, name = "大师"},
}

-- 帮助文本
local HELP_TEXT = [[【诡秘之主D20规则 - 帮助】
.诡秘 [数量]         随机生成人物属性（2d3，2~6）
.诡秘4.0 [数量]      使用4.0预览属性表生成
.gm<技能/属性>       D20技能或属性检定
  手动加值：.gm力量+2 / .gm力量5
  改判属性：.gm驯兽/教育
  奖励投：.gmb力量 / .gm 优势 力量
  惩罚投：.gmp力量 / .gm 劣势 力量
.gmsc [损失骰]        理智检定（rd20 vs 理智）
  .gmsc                 默认损失 1/1d2
  .gmsc 1d2/1d4         成功损失1d2，失败损失1d4
.gm 刷新/.gm 更新    根据序列/消化/位格计算全部衍生属性
  自动推导位格：低/中序列→圣者→天使→真神
  神性补正：圣者×2 天使×4 天使之王×6 真神×8
  衍生属性：血量/灵性/理智/物防/意防/体强/灵强/移动力
.gmri                先攻检定（rd20 + 敏捷）
.gminit list/.clr/del 先攻列表管理
.gmsn                 查看角色卡摘要（hp/敏捷/mp/san）

—— Dice! 角色卡录入指令 ——
.pc new <卡名>           新建角色卡（如 .pc new 克莱恩）
.pc tag <卡名>           绑定本群使用的角色卡
.st <属性名> <值>        录入属性值到当前绑卡
.st <技能名> <值>        录入技能等级(0~6)
.st 位格3.5              手动设天使之王位格（序列1时用）
例：
  .pc new 克莱恩
  .pc tag 克莱恩
  .st 力量 5
  .st 序列 4
  .st 格斗 2
  .gm 刷新
]]

-- ============================================================
--  工具函数
-- ============================================================

-- 简单模板替换（{var} → value）
local function t(tmpl, vars)
    if not vars then return tmpl end
    local s = tmpl
    for k, v in pairs(vars) do
        s = string.gsub(s, "{" .. k .. "}", tostring(v))
    end
    return s
end

local function roll_stat()
    return ranint(1, 3) + ranint(1, 3)
end

local function trim(s)
    if not s then return "" end
    return (string.gsub(s, "^%s*(.-)%s*$", "%1"))
end

local function starts_with(s, prefix)
    return string.sub(s, 1, #prefix) == prefix
end

-- 从 Dice! 角色卡读取属性值（尝试中英文别名）
local function get_card_attr(gid, userID, stat_name)
    local aliases = ATTR_ALIASES[stat_name]
    if not aliases then
        local val = getPlayerCardAttr(userID, gid, stat_name, -999)
        if val and val ~= -999 then return val end
        return 0
    end
    for _, alias in ipairs(aliases) do
        local val = getPlayerCardAttr(userID, gid, alias, -999)
        if val and val ~= -999 then return val end
    end
    return 0
end

local function get_card_skill(gid, userID, skill_name)
    local val = getPlayerCardAttr(userID, gid, skill_name, -999)
    if val and val ~= -999 then return val end
    return 0
end

local function get_card_san(gid, userID)
    for _, san_name in ipairs(SAN_NAMES) do
        local val = getPlayerCardAttr(userID, gid, san_name, -999)
        if val and val ~= -999 then return val end
    end
    local will = get_card_attr(gid, userID, "意志")
    if will > 0 then return 10 + will end
    return 10
end

local function parse_skill_level(skill_value)
    if not skill_value or skill_value < 0 then skill_value = 0 end
    if skill_value > 6 then skill_value = 6 end
    local lv = SKILL_LEVELS[skill_value + 1]
    return lv.name, lv.bonus
end

-- 统一获取显示名称：.nn 昵称 > 卡片姓名 > QQ号
local function get_display_name(userID, gid)
    local name = getUserConf(userID, "nick", nil)
    if not name then name = getPlayerCardAttr(userID, gid, "姓名", nil) end
    if not name then name = tostring(userID) end
    return name
end

local function int_str(n)
    if not n or type(n) ~= "number" then return "0" end
    return string.format("%.0f", n)
end

-- ============================================================
--  属性生成
-- ============================================================

local function generate_attrs()
    local stats = {}
    stats["str"] = roll_stat()
    stats["con"] = roll_stat()
    stats["dex"] = roll_stat()
    stats["app"] = roll_stat()
    stats["int"] = roll_stat()
    stats["pow"] = roll_stat()
    stats["edu"] = roll_stat()
    stats["luck"] = roll_stat()
    stats["lingx"] = roll_stat()
    stats["int1"] = roll_stat()
    return stats
end

local function format_attrs(stats, is_v4)
    local attrs = is_v4 and ATTRS_V4 or ATTRS_V3
    local total_all = 0
    local total_no_luck = 0
    local vals = {}
    for _, attr in ipairs(attrs) do
        local val = stats[attr.var] or 0
        total_all = total_all + val
        if attr.var ~= "luck" then
            total_no_luck = total_no_luck + val
        end
        table.insert(vals, attr.name .. ":" .. int_str(val))
    end

    local lines = {}
    for i = 1, #vals, 3 do
        local buf = {}
        for j = 0, 2 do
            if i + j <= #vals then
                table.insert(buf, vals[i + j])
            end
        end
        table.insert(lines, table.concat(buf, " "))
    end
    table.insert(lines, "［" .. int_str(total_no_luck) .. "/" .. int_str(total_all) .. "］")

    local result = table.concat(lines, "\n")
    if is_v4 then
        result = result .. "\n\n" .. T_ATTR_V4_NOTE
    end
    return result
end

-- ============================================================
--  命令解析
-- ============================================================

local function parse_guimi_tail(tail)
    tail = trim(tail)
    local result = {sub_cmd = "attr", count = 1, error = nil, tail_for_gm = nil}

    if tail == "" or tail == "3.0" or tail == "3.5" then return result end
    if tail == "4.0" then result.sub_cmd = "attr_v4"; return result end

    local num = tonumber(tail)
    if num then
        if num < 1 then result.error = T_ERR_PARAM; return result end
        if num > MAX_GEN then result.error = T_ERR_TOO_MANY; return result end
        result.count = num; return result
    end

    if starts_with(tail, "4.0") then
        result.sub_cmd = "attr_v4"
        local after = trim(string.sub(tail, 4))
        local anum = tonumber(after)
        if after == "" then return result end
        if anum then
            if anum < 1 then result.error = T_ERR_PARAM
            elseif anum > MAX_GEN then result.error = T_ERR_TOO_MANY
            else result.count = anum end
        else result.tail_for_gm = tail end
        return result
    end

    if starts_with(tail, "3.0") or starts_with(tail, "3.5") then
        local after = trim(string.sub(tail, 4))
        local anum = tonumber(after)
        if after == "" then return result end
        if anum then
            if anum < 1 then result.error = T_ERR_PARAM
            elseif anum > MAX_GEN then result.error = T_ERR_TOO_MANY
            else result.count = anum end
        else result.tail_for_gm = tail end
        return result
    end

    result.tail_for_gm = tail
    return result
end

local function parse_manual_modifier(raw_target)
    if not raw_target or raw_target == "" then
        return raw_target, nil, nil, nil, nil
    end

    local override_attr = nil
    local roll_mode = nil
    local target = raw_target

    local function extract_rm(tt, keyword, mode)
        local len = #keyword
        if #tt >= len + 1 and string.sub(tt, -len) == keyword
           and string.sub(tt, -(len + 1), -(len + 1)) == " " then
            return trim(string.sub(tt, 1, -(len + 2))), mode
        end
        return nil, nil
    end

    local nt, rm
    nt, rm = extract_rm(target, "adv", "adv")
    if nt then target = nt; roll_mode = rm end
    if not roll_mode then nt, rm = extract_rm(target, "dis", "dis"); if nt then target = nt; roll_mode = rm end end
    if not roll_mode then nt, rm = extract_rm(target, "优势", "adv"); if nt then target = nt; roll_mode = rm end end
    if not roll_mode then nt, rm = extract_rm(target, "劣势", "dis"); if nt then target = nt; roll_mode = rm end end

    local slash_pos = string.find(target, "/")
    if slash_pos then
        override_attr = trim(string.sub(target, slash_pos + 1))
        target = trim(string.sub(target, 1, slash_pos - 1))
    end

    local sign_start = string.find(target, "[%+%-]%d+")
    if sign_start then
        local mod_str = string.sub(target, sign_start)
        local total_mod = 0
        for ns in string.gmatch(mod_str, "[%+%-]%d+") do
            total_mod = total_mod + tonumber(ns)
        end
        local clean = trim(string.sub(target, 1, sign_start - 1))
        if clean ~= "" then
            return clean, total_mod, "adjust", override_attr, roll_mode
        end
    end

    local digit_start, digit_end = string.find(target, "%d+$")
    if digit_start then
        local num = tonumber(string.sub(target, digit_start, digit_end))
        local clean = trim(string.sub(target, 1, digit_start - 1))
        if clean ~= "" then
            return clean, num, "absolute", override_attr, roll_mode
        end
    end

    return target, nil, nil, override_attr, roll_mode
end

local function fuzzy_match(target)
    if ALL_ATTR_NAMES[target] then return target, true end
    if SKILL_ATTR_MAP[target] then return target, false end
    for skill_name, _ in pairs(SKILL_ATTR_MAP) do
        if starts_with(skill_name, target) then return skill_name, false end
    end
    for _, attr in ipairs(ATTRS_V3) do
        if starts_with(attr.name, target) then return attr.name, true end
    end
    for _, attr in ipairs(ATTRS_V4) do
        if starts_with(attr.name, target) then return attr.name, true end
    end
    return target, false
end

-- ============================================================
--  D20 检定核心
-- ============================================================

local function perform_d20_check(gid, userID, target, nick, extra_attr, extra_skill,
                                  absolute_attr, absolute_skill, override_attr, roll_mode)
    local d20, roll_tag
    if roll_mode == "adv" then
        local d1, d2 = ranint(1, 20), ranint(1, 20)
        d20 = math.max(d1, d2)
        roll_tag = t(T_D20_TAG_ADV, {d1 = int_str(d1), d2 = int_str(d2), d20 = int_str(d20)})
    elseif roll_mode == "dis" then
        local d1, d2 = ranint(1, 20), ranint(1, 20)
        d20 = math.min(d1, d2)
        roll_tag = t(T_D20_TAG_DIS, {d1 = int_str(d1), d2 = int_str(d2), d20 = int_str(d20)})
    else
        d20 = ranint(1, 20)
        roll_tag = nil
    end

    -- 用 ALL_ATTR_NAMES 判断（含 V3+V4 属性，避免 V4 属性误判为技能）
    local is_skill = not ALL_ATTR_NAMES[target]
    local linked_attr_name
    if is_skill then
        linked_attr_name = override_attr or SKILL_ATTR_MAP[target] or "力量"
    else
        linked_attr_name = target
    end

    local card_attr = get_card_attr(gid, userID, linked_attr_name)

    local attr_val, attr_display
    if absolute_attr then
        attr_val = absolute_attr
        attr_display = linked_attr_name .. "(" .. int_str(attr_val) .. " 手动指定)"
    else
        local extra_a = extra_attr or 0
        attr_val = card_attr + extra_a
        if extra_a ~= 0 then
            attr_display = linked_attr_name .. "(卡片" .. int_str(card_attr) .. " + 调整" .. string.format("%+d", extra_a) .. ")"
        else
            attr_display = linked_attr_name .. "(" .. int_str(card_attr) .. ")"
        end
    end

    local has_manual = (absolute_attr or absolute_skill or extra_attr or extra_skill)
    local tags = {}
    if has_manual then table.insert(tags, T_D20_TAG_MANUAL) end
    if roll_tag then table.insert(tags, roll_tag) end
    local tag_str = table.concat(tags, " ")

    local lines = {}
    table.insert(lines, t(T_D20_TITLE, {nick = nick, target = target, tag = tag_str}))

    local bonus = attr_val
    local skill_info = ""
    local skill_bonus = 0

    if is_skill then
        local card_skill = get_card_skill(gid, userID, target)
        local level_name, card_skill_bonus = parse_skill_level(card_skill)

        if absolute_skill then
            local lv_name, sk_bonus = parse_skill_level(absolute_skill)
            skill_bonus = sk_bonus
            skill_info = " + 技能" .. target .. "(手动指定 等级" .. int_str(absolute_skill) .. " " .. lv_name .. ":" .. string.format("%+d", sk_bonus) .. ")"
        else
            local extra_s = extra_skill or 0
            skill_bonus = card_skill_bonus + extra_s
            if extra_s ~= 0 then
                skill_info = " + 技能" .. target .. "(卡片" .. level_name .. ":" .. string.format("%+d", card_skill_bonus) .. " + 调整" .. string.format("%+d", extra_s) .. ")"
            else
                skill_info = " + 技能" .. target .. "(" .. level_name .. ":" .. string.format("%+d", skill_bonus) .. ")"
            end
        end
        bonus = attr_val + skill_bonus
    end

    table.insert(lines, t(T_D20_LINE, {d20 = int_str(d20), attr_display = attr_display, skill_info = skill_info}))
    local total = d20 + bonus
    table.insert(lines, t(T_D20_RESULT, {total = int_str(total)}))

    if d20 == 20 then
        table.insert(lines, t(T_D20_CRIT_SUCCESS, {total = int_str(total)}))
    elseif d20 == 1 then
        table.insert(lines, t(T_D20_CRIT_FAIL, {total = int_str(total)}))
    end

    return table.concat(lines, "\n")
end

-- 执行 .gm 检定
local function do_gm_check(msg, raw_target, external_roll_mode)
    if not raw_target or raw_target == "" then
        return T_ERR_NO_SKILL
    end

    local gid = msg.fromGroup
    local userID = msg.fromQQ
    local nick = get_display_name(userID, gid)

    local clean_target, manual_mod, mod_mode, override_attr, parsed_roll_mode =
        parse_manual_modifier(raw_target)

    if external_roll_mode then parsed_roll_mode = external_roll_mode end

    if not clean_target then
        clean_target = raw_target; manual_mod = nil; mod_mode = nil; override_attr = nil
    end

    local final_target, is_attr = fuzzy_match(clean_target)
    local is_skill = not is_attr

    -- 拒绝衍生属性/特殊字段的检定
    if GM_EXCLUDED_TARGETS[final_target] then
        return t(T_ERR_EXCLUDED, {target = final_target})
    end

    if manual_mod then
        if mod_mode == "absolute" then
            if is_skill then
                return perform_d20_check(gid, userID, final_target, nick, nil, nil, nil, manual_mod, override_attr, parsed_roll_mode)
            else
                return perform_d20_check(gid, userID, final_target, nick, nil, nil, manual_mod, nil, override_attr, parsed_roll_mode)
            end
        else
            if is_skill then
                return perform_d20_check(gid, userID, final_target, nick, nil, manual_mod, nil, nil, override_attr, parsed_roll_mode)
            else
                return perform_d20_check(gid, userID, final_target, nick, manual_mod, nil, nil, nil, override_attr, parsed_roll_mode)
            end
        end
    else
        return perform_d20_check(gid, userID, final_target, nick, nil, nil, nil, nil, override_attr, parsed_roll_mode)
    end
end

-- ============================================================
--  理智检定 / 衍生属性 / 先攻
-- ============================================================

local function roll_dice_expr(expr)
    if not expr or expr == "" then return 1, 1, 0 end
    expr = string.lower(trim(expr))
    local count, sides = string.match(expr, "^(%d*)[dD](%d+)$")
    if sides then
        count = (count == "" or not count) and 1 or tonumber(count)
        sides = tonumber(sides)
        local total = 0
        for _ = 1, count do total = total + ranint(1, sides) end
        return count, sides, total
    end
    local num = tonumber(expr)
    if num then return 1, 1, num end
    return 1, 1, 0
end

-- 位格推导（序列 → 位格等级 + 神性补正）
local function tier_from_level(level)
    if level >= 4 then return "真神", 8
    elseif level >= 3.5 then return "天使之王", 6
    elseif level >= 3 then return "天使", 4
    elseif level >= 2 then return "圣者", 2
    elseif level >= 1 then return "中序列", 0
    elseif level >= 0 then return "低序列", 0
    else return "普通人", 0 end
end

local function get_tier(seq_raw, tier_override)
-- 位格推导（序列 → 位格等级 + 神性补正）
    local tier_level, tier_name, divinity, seq_count
    if seq_raw then
        local seq = tonumber(seq_raw) or 0
        seq_count = math.max(10 - seq, 0)
        local level
        if seq >= 9 then level = 0           -- 低序列 (seq 9-8)
        elseif seq >= 7 then level = 1       -- 中序列 (seq 7-5)
        elseif seq >= 4 then level = 2       -- 圣者   (seq 4-3)
        elseif seq >= 2 then level = 3       -- 天使   (seq 2)
        elseif seq >= 1 then level = 3       -- 天使   (seq 1, 天使之王走手动覆盖)
        else level = 4 end                    -- 真神   (seq 0)
        tier_name, divinity = tier_from_level(level)
        tier_level = level
    else
        tier_level, tier_name, divinity, seq_count = -1, "普通人", 0, 0
    end
    -- 用户手动设了不同的位格（如天使之王 3.5），覆盖自动推导
    -- 仅当手动值与推导值在同一整数区间内才生效（微调场景）；
    -- 否则说明序列已变更，旧位格失效，以推导值为准
    if tier_override and tonumber(tier_override) then
        local ov = tonumber(tier_override)
        if ov ~= tier_level and math.floor(ov) == math.floor(tier_level) then
            tier_level = ov
            tier_name, divinity = tier_from_level(ov)
        end
    end
    return tier_level, tier_name, divinity, seq_count
end

local function do_refresh(msg)
    local gid = msg.fromGroup
    local userID = msg.fromQQ
    local nick = get_display_name(userID, gid)
    local seq_raw = getPlayerCardAttr(userID, gid, "序列", nil)
    -- 消化/消化度 同义词兼容
    local digest = getPlayerCardAttr(userID, gid, "消化", -999)
    if not digest or digest == -999 then
        digest = getPlayerCardAttr(userID, gid, "消化度", -999)
    end
    if not digest or digest == -999 then digest = 0 end
    local con = get_card_attr(gid, userID, "体质")
    local pow_val = get_card_attr(gid, userID, "意志")
    local int_val = get_card_attr(gid, userID, "灵感")
    local dex = get_card_attr(gid, userID, "敏捷")
    local str_val = get_card_attr(gid, userID, "力量")
    local dodge = get_card_skill(gid, userID, "闪避")

    -- 位格推导（有卡上位格时优先，否则从序列推导）
    local card_tier = getPlayerCardAttr(userID, gid, "位格", nil)
    local tier_level, tier_name, divinity, seq_count = get_tier(seq_raw, card_tier)
    local digest_bonus = math.floor(digest / 5)

    -- 神性倍数：无神性时乘 1（不变）
    local div_mult = math.max(divinity, 1)

    -- 核心衍生属性（规则书原文公式 + 神性补正）
    local base_hp = 10 + con + seq_count * con + digest_bonus
    local base_mp = pow_val + int_val + seq_count * int_val + digest_bonus
    local base_move = str_val + dex

    local hp_new = base_hp * div_mult
    local mp_new = base_mp * div_mult
    local san_new = 10 + pow_val
    local move = base_move * div_mult

    -- 防御属性（规则书第三 + 八章）
    local phys_def = 10 + dex + dodge + divinity
    local will_def = 10 + pow_val + divinity
    local body_str = 10 + con
    -- 灵体强度：灵感 + 意志 + 体质/2（向上取整）
    local soul_str = int_val + pow_val + math.floor((con + 1) / 2)

    -- 写入卡片
    setPlayerCardAttr(userID, gid, "血量上限", hp_new)
    setPlayerCardAttr(userID, gid, "血量", hp_new)
    setPlayerCardAttr(userID, gid, "灵性", mp_new)
    setPlayerCardAttr(userID, gid, "理智", san_new)
    setPlayerCardAttr(userID, gid, "物理防御", phys_def)
    setPlayerCardAttr(userID, gid, "意志防御", will_def)
    setPlayerCardAttr(userID, gid, "身体强度", body_str)
    setPlayerCardAttr(userID, gid, "灵体强度", soul_str)
    setPlayerCardAttr(userID, gid, "移动力", move)
    -- 位格由序列自动推导写入（天使之王需手动 .st 位格3.5 覆盖）
    if seq_raw then
        setPlayerCardAttr(userID, gid, "位格", tier_level)
    end

    local seq_info
    if seq_raw then
        seq_info = t(T_REFRESH_SEQ_INFO, {seq = int_str(seq_raw), mult = int_str(seq_count)})
    else
        seq_info = T_REFRESH_NO_SEQ
    end

    local tier_info = ""
    if seq_raw then
        tier_info = t(T_REFRESH_TIER, {
            seq_raw = int_str(seq_raw), tier_level = tostring(tier_level),
            tier_name = tier_name, divinity = int_str(divinity)
        })
    end

    return t(T_REFRESH_SUCCESS, {
        nick = nick, seq_info = seq_info, tier_info = tier_info,
        digest = int_str(digest), bonus = int_str(digest_bonus),
        hp = int_str(hp_new), mp = int_str(mp_new), san = int_str(san_new),
        phys_def = int_str(phys_def), will_def = int_str(will_def),
        body_str = int_str(body_str), soul_str = int_str(soul_str), move = int_str(move)
    })
end

-- ============================================================
--  指令处理函数（全局，供 msg_order 引用）
-- ============================================================

function gm_handle_guimi(msg)
    local fromMsg = msg.fromMsg
    local rest = string.sub(fromMsg, 2)
    local tail = ""
    if starts_with(rest, "诡秘") then
        tail = trim(string.sub(rest, 7))
    end

    local parsed = parse_guimi_tail(tail)

    if parsed.tail_for_gm then
        return do_gm_check(msg, parsed.tail_for_gm, nil)
    end
    if parsed.error then return parsed.error end

    local nick = get_display_name(msg.fromQQ, msg.fromGroup)
    local is_v4 = (parsed.sub_cmd == "attr_v4")

    local title = t(T_ATTR_TITLE, {nick = nick})
    for _ = 1, parsed.count do
        title = title .. "\n\n" .. format_attrs(generate_attrs(), is_v4)
    end
    return title
end

function gm_handle_gm_family(msg)
    local fromMsg = msg.fromMsg
    local userID = msg.fromQQ
    local gid = msg.fromGroup
    local rest = string.sub(fromMsg, 2)

    -- === .gmsn ===（必须在 .gmsc 之前，防止被 .gm 误匹配）
    if starts_with(rest, "gmsn") or starts_with(rest, "GMSN") then
        local nick = get_display_name(userID, gid)
        -- .nn 同步到卡片姓名
        local name = nick
        setPlayerCardAttr(userID, gid, "姓名", name)
        -- hp: 优先读 Dice! 原生"生命"(.st hp-1 操作这个), 回退读"血量"
        local hp = getPlayerCardAttr(userID, gid, "生命", -999)
        if not hp or hp == -999 then
            hp = getPlayerCardAttr(userID, gid, "血量", -999)
        end
        if not hp or hp == -999 then hp = 0 end
        -- max_hp: 上限
        local max_hp = getPlayerCardAttr(userID, gid, "血量上限", -999)
        if not max_hp or max_hp == -999 then max_hp = 0 end
        local hp_str
        if max_hp > 0 then
            hp_str = int_str(hp) .. "/" .. int_str(max_hp)
        else
            hp_str = (hp ~= 0) and int_str(hp) or "?"
        end
        local dex = get_card_attr(gid, userID, "敏捷")
        local mp  = get_card_attr(gid, userID, "灵性")
        local san = get_card_san(gid, userID)
        local function vs(v)
            if v and v ~= 0 then return int_str(v) else return "?" end
        end
        local card_text = name .. " hp" .. hp_str .. " 灵性" .. vs(mp) .. " 敏捷" .. vs(dex) .. " san" .. vs(san)
        if gid and gid ~= "0" then
            setGroupConf(gid, "card#" .. userID, card_text)
        end
        return card_text
    end

    -- === .gmsc ===
    if starts_with(rest, "gmsc") or starts_with(rest, "GMSC") then
        local tail = trim(string.sub(rest, 5))
        local sc_success, sc_fail = nil, nil
        if tail ~= "" then
            local parts = {}
            for part in string.gmatch(tail, "[^/%s]+") do
                table.insert(parts, part)
            end
            if #parts >= 1 then sc_success = parts[1] end
            if #parts >= 2 then sc_fail = parts[2] end
        end
        if not sc_success then sc_success = "1" end
        if not sc_fail then sc_fail = "1d2" end

        local current_san = get_card_san(gid, userID)
        local d20 = ranint(1, 20)
        local success = (d20 <= current_san)
        local nick = get_display_name(userID, gid)

        local lines = {}
        table.insert(lines, t(T_SC_TITLE, {nick = nick}))
        table.insert(lines, t(T_SC_CHECK, {d20 = int_str(d20), san = int_str(current_san)}))

        local loss_expr, loss
        if success then
            table.insert(lines, t(T_SC_SUCCESS, {d20 = int_str(d20), san = int_str(current_san)}))
            loss_expr = sc_success
            _, _, loss = roll_dice_expr(sc_success)
        else
            table.insert(lines, t(T_SC_FAIL, {d20 = int_str(d20), san = int_str(current_san)}))
            loss_expr = sc_fail
            _, _, loss = roll_dice_expr(sc_fail)
        end

        table.insert(lines, t(T_SC_LOSS, {expr = loss_expr, loss = int_str(loss)}))
        local new_san = math.max(0, current_san - loss)
        setPlayerCardAttr(userID, gid, "理智", new_san)
        table.insert(lines, t(T_SC_CHANGE, {old = int_str(current_san), new = int_str(new_san)}))

        -- 独立 if（非互斥：理智从 9 → 1 同时触发半疯+真疯）
        if new_san <= 0 and current_san > 0 then
            table.insert(lines, T_SC_LOST)
        end
        if new_san <= 2 and current_san > 2 then
            table.insert(lines, T_SC_TRUE_MAD)
        end
        if new_san <= 8 and current_san > 8 then
            table.insert(lines, T_SC_HALF_MAD)
        end

        return table.concat(lines, "\n")
    end

    -- === .gmri ===
    if starts_with(rest, "gmri") or starts_with(rest, "GMRI") then
        local nick = get_display_name(userID, gid)
        local d20 = ranint(1, 20)
        local dex = get_card_attr(gid, userID, "敏捷")
        local total = d20 + dex
        if gid and gid ~= "0" then
            local entry = nick .. "=" .. int_str(total)
            local old_list = getGroupConf(gid, "guimi_init_list", "")
            local new_list
            if old_list == "" then
                new_list = entry
            else
                new_list = old_list .. ", " .. entry
            end
            setGroupConf(gid, "guimi_init_list", new_list)
        end
        return t(T_RI_CHECK, {nick = nick, d20 = int_str(d20), dex = int_str(dex), total = int_str(total)})
    end

    -- === .gminit ===（先攻列表管理：list / clr / del）
    if starts_with(rest, "gminit") or starts_with(rest, "GMINIT") then
        local tail = trim(string.sub(rest, 7))
        if tail == "" or string.lower(tail) == "list" then
            local init_list = getGroupConf(gid, "guimi_init_list", "")
            if init_list == "" then return "先攻列表为空" end
            local lines = {"【先攻列表】"}
            local entries = {}
            for entry in string.gmatch(init_list, "[^,]+") do
                table.insert(entries, trim(entry))
            end
            for i, e in ipairs(entries) do
                table.insert(lines, i .. ". " .. e)
            end
            return table.concat(lines, "\n")
        elseif tail == "clr" then
            setGroupConf(gid, "guimi_init_list", "")
            return "先攻列表已清除"
        elseif starts_with(tail, "del ") then
            local target = trim(string.sub(tail, 5))
            if target == "" then return "用法: .gminit del <名称>" end
            local init_list = getGroupConf(gid, "guimi_init_list", "")
            if init_list == "" then return "先攻列表为空" end
            local new_entries = {}
            local found = false
            for entry in string.gmatch(init_list, "[^,]+") do
                local e = trim(entry)
                if starts_with(e, target .. "=") then
                    found = true
                else
                    table.insert(new_entries, e)
                end
            end
            if not found then return "未找到: " .. target end
            setGroupConf(gid, "guimi_init_list", table.concat(new_entries, ", "))
            return "已移除: " .. target
        else
            return "用法: .gminit list / .gminit clr / .gminit del <名称>"
        end
    end

    -- === .gmb ===
    if starts_with(rest, "gmb") or starts_with(rest, "GMB") then
        local tail = trim(string.sub(rest, 4))
        if tail == "" then return T_ERR_GM_NO_TARGET end
        if tonumber(tail) then
            local num = tonumber(tail)
            if num < 1 then return T_ERR_PARAM end
            if num > MAX_GEN then return T_ERR_TOO_MANY end
            local nick = get_display_name(userID, gid)
            local title = t(T_ATTR_TITLE, {nick = nick})
            for _ = 1, num do title = title .. "\n\n" .. format_attrs(generate_attrs(), false) end
            return title
        end
        return do_gm_check(msg, tail, "adv")
    end

    -- === .gmp ===
    if starts_with(rest, "gmp") or starts_with(rest, "GMP") then
        local tail = trim(string.sub(rest, 4))
        if tail == "" then return T_ERR_GM_NO_TARGET end
        if tonumber(tail) then
            local num = tonumber(tail)
            if num < 1 then return T_ERR_PARAM end
            if num > MAX_GEN then return T_ERR_TOO_MANY end
            local nick = get_display_name(userID, gid)
            local title = t(T_ATTR_TITLE, {nick = nick})
            for _ = 1, num do title = title .. "\n\n" .. format_attrs(generate_attrs(), false) end
            return title
        end
        return do_gm_check(msg, tail, "dis")
    end

    -- === .gm ===
    local tail = trim(string.sub(rest, 3))

    if tail == "" then return T_ERR_NO_SKILL end
    if string.lower(tail) == "help" or tail == "帮助" then return HELP_TEXT end
    if tail == "刷新" or tail == "更新" then return do_refresh(msg) end

    if starts_with(tail, "优势") then
        local inner = trim(string.sub(tail, 7))
        if inner ~= "" then return do_gm_check(msg, inner, "adv")
        else return T_ERR_GM_NO_TARGET end
    end
    if starts_with(tail, "劣势") then
        local inner = trim(string.sub(tail, 7))
        if inner ~= "" then return do_gm_check(msg, inner, "dis")
        else return T_ERR_GM_NO_TARGET end
    end

    if tonumber(tail) then
        local num = tonumber(tail)
        if num < 1 then return T_ERR_PARAM end
        if num > MAX_GEN then return T_ERR_TOO_MANY end
        local nick = get_display_name(userID, gid)
        local title = t(T_ATTR_TITLE, {nick = nick})
        for _ = 1, num do title = title .. "\n\n" .. format_attrs(generate_attrs(), false) end
        return title
    end

    return do_gm_check(msg, tail, nil)
end

-- ============================================================
--  指令注册
-- ============================================================

msg_order = {}
msg_order[".诡秘"] = "gm_handle_guimi"
msg_order["。诡秘"] = "gm_handle_guimi"

msg_order[".gm"] = "gm_handle_gm_family"
msg_order["。gm"] = "gm_handle_gm_family"
msg_order[".gmb"] = "gm_handle_gm_family"
msg_order["。gmb"] = "gm_handle_gm_family"
msg_order[".gmp"] = "gm_handle_gm_family"
msg_order["。gmp"] = "gm_handle_gm_family"
msg_order[".gmri"] = "gm_handle_gm_family"
msg_order["。gmri"] = "gm_handle_gm_family"
msg_order[".gmsc"] = "gm_handle_gm_family"
msg_order["。gmsc"] = "gm_handle_gm_family"
msg_order[".gmsn"] = "gm_handle_gm_family"
msg_order["。gmsn"] = "gm_handle_gm_family"
msg_order[".gminit"] = "gm_handle_gm_family"
msg_order["。gminit"] = "gm_handle_gm_family"
