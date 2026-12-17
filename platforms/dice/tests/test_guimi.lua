-- Offline regression tests for platforms/dice (no Dice! host install required).
-- Run from the GuimiRulePlugin repository root:
--   lua5.4 platforms/dice/tests/test_guimi.lua
-- or from platforms/dice:
--   lua5.4 tests/test_guimi.lua

local script_path = (arg and arg[0]) or "platforms/dice/tests/test_guimi.lua"
local script_dir = string.match(script_path, "^(.*)[/\\][^/\\]+$") or "."
local source_path = script_dir .. "/../guimi_rule.lua"
local source_file = assert(io.open(source_path, "rb"), "cannot open " .. source_path)
local source = source_file:read("*a")
source_file:close()

-- Mutable host doubles. Functions in the plugin resolve these globals at call time.
local H = {
    cards = {},
    group = {},
    random = {},
    writes = {},
    nick = "克莱恩",
    user = "10001",
    group_id = "g1",
}

local function reset(cards, opts)
    H.cards = cards or {}
    H.group = {}
    H.random = {}
    H.writes = {}
    H.nick = (opts and opts.nick) or "克莱恩"
    H.user = (opts and opts.user) or "10001"
    H.group_id = (opts and opts.group_id) or "g1"
end

local function queue(...)
    for _, group in ipairs({...}) do
        if type(group) == "table" then
            for _, v in ipairs(group) do table.insert(H.random, v) end
        else
            table.insert(H.random, group)
        end
    end
end

local function repeat_queue(pair, times)
    for _ = 1, times do
        for _, v in ipairs(pair) do table.insert(H.random, v) end
    end
end

function getUserConf(userID, key, default)
    if key == "nick" then return H.nick end
    return default
end

function getPlayerCardAttr(userID, gid, name, default)
    local value = H.cards[name]
    if value == nil then return default end
    return value
end

function setPlayerCardAttr(userID, gid, name, value)
    H.cards[name] = value
    table.insert(H.writes, {name = name, value = value})
end

function ranint(low, high)
    local value
    if #H.random == 0 then
        value = math.floor((low + high) / 2)
    else
        value = table.remove(H.random, 1)
    end
    assert(value >= low and value <= high, "queued roll " .. tostring(value) .. " outside " .. low .. ".." .. high)
    return value
end

function setGroupConf(gid, key, value)
    H.group[key] = value
end

function getGroupConf(gid, key, default)
    local value = H.group[key]
    if value == nil then return default end
    return value
end

local api = assert(load(source .. [[

return {
    generate_attrs = generate_attrs,
    format_attrs = format_attrs,
    parse_guimi_tail = parse_guimi_tail,
    parse_manual_modifier = parse_manual_modifier,
    fuzzy_match = fuzzy_match,
    perform_d20_check = perform_d20_check,
    do_gm_check = do_gm_check,
    roll_dice_expr = roll_dice_expr,
    get_card_attr = get_card_attr,
    get_card_skill = get_card_skill,
    get_card_san = get_card_san,
    parse_skill_level = parse_skill_level,
    get_display_name = get_display_name,
}
]], "@guimi_rule.lua"))()

local tests = {}
local function test(name, fn) table.insert(tests, {name = name, fn = fn}) end

local function eq(actual, expected, message)
    if actual ~= expected then
        error((message or "values differ") .. "\nexpected: " .. tostring(expected) ..
              "\nactual:   " .. tostring(actual), 2)
    end
end

local function contains(haystack, needle, message)
    if type(haystack) ~= "string" or not string.find(haystack, needle, 1, true) then
        error((message or "substring not found") .. "\nneedle: " .. tostring(needle) ..
              "\nin:     " .. tostring(haystack), 2)
    end
end

local function not_contains(haystack, needle, message)
    if type(haystack) == "string" and string.find(haystack, needle, 1, true) then
        error((message or "unexpected substring") .. "\nneedle: " .. needle .. "\nin: " .. haystack, 2)
    end
end

local function dispatch(text)
    local best_prefix, best_handler = nil, nil
    for prefix, handler in pairs(msg_order) do
        if string.sub(text, 1, #prefix) == prefix and (not best_prefix or #prefix > #best_prefix) then
            best_prefix, best_handler = prefix, handler
        end
    end
    assert(best_handler, "no msg_order handler for " .. text)
    return _G[best_handler]({fromMsg = text, fromQQ = H.user, fromGroup = H.group_id})
end

local function base_cards()
    return {
        ["力量"] = 5, ["教育"] = 7, ["格斗"] = 1, ["敏捷"] = 4, ["意志"] = 6, ["灵感"] = 6,
        ["侦查"] = 1, ["理智"] = 15, ["灵性"] = 7, ["生命"] = 12, ["血量上限"] = 20,
    }
end

test("v3 attribute generation uses ten d3 pairs", function()
    reset(base_cards())
    repeat_queue({1, 2}, 10)
    local text = dispatch(".诡秘")
    eq(text,
        "<克莱恩>命运的馈赠在暗处已标注好了价码：\n\n" ..
        "力量:3 体质:3 敏捷:3\n魅力:3 灵感:3 意志:3\n教育:3 幸运:3\n［21/24］")
end)

test("v4 attribute generation uses nine attributes and v4 note", function()
    reset(base_cards())
    repeat_queue({2, 2}, 10)
    local text = dispatch(".诡秘4.0")
    contains(text, "力量:4 体质:4 敏捷:4\n心灵:4 智力:4 灵感:4\n精神:4 意志:4 幸运:4\n［32/36］")
    contains(text, "\n\n（4.0属性为测试内容，非最终版本）")
end)

test("attribute count validation and generator to gm fallback", function()
    reset(base_cards())
    eq(dispatch(".gm 11"), '"你应该去向伟大的宿命之环祈祷，这要观察的【命运】也太多了，我没这么大能耐。"')
    local parsed = api.parse_guimi_tail("4.0 2")
    eq(parsed.sub_cmd, "attr_v4")
    eq(parsed.count, 2)
    parsed = api.parse_guimi_tail("力量")
    eq(parsed.tail_for_gm, "力量")
    -- ".诡秘 力量" is routed to the normal GM check, exactly like the port.
    queue(12)
    local text = dispatch(".诡秘 力量")
    contains(text, "rd20(12) + 力量(5)")
    contains(text, "= 17")
end)

test("skill level table clamps and uses 0-based level codes", function()
    local expected = {
        {"未受训", -4}, {"受训", 2}, {"熟练", 4}, {"进阶", 5},
        {"精通", 6}, {"博学", 7}, {"大师", 8},
    }
    eq(select(1, api.parse_skill_level(-2)), "未受训")
    eq(select(2, api.parse_skill_level(-2)), -4)
    for value = 0, 6 do
        local name, bonus = api.parse_skill_level(value)
        eq(name, expected[value + 1][1])
        eq(bonus, expected[value + 1][2])
    end
    local name, bonus = api.parse_skill_level(9)
    eq(name, "大师")
    eq(bonus, 8)
end)

test("manual modifier parser keeps its Lua forms", function()
    local target, mod, mode, override = api.parse_manual_modifier("力量+5")
    eq(target, "力量"); eq(mod, 5); eq(mode, "adjust"); eq(override, nil)
    target, mod, mode, override = api.parse_manual_modifier("格斗-2")
    eq(target, "格斗"); eq(mod, -2); eq(mode, "adjust")
    target, mod, mode, override = api.parse_manual_modifier("格斗+2+3")
    eq(mod, 5)
    target, mod, mode = api.parse_manual_modifier("力量5")
    eq(target, "力量"); eq(mod, 5); eq(mode, "absolute")
    target, mod, mode, override = api.parse_manual_modifier("格斗+3/灵感")
    eq(target, "格斗"); eq(mod, 3); eq(override, "灵感")
    target, mod, mode, override = api.parse_manual_modifier("力量 adv")
    eq(target, "力量"); eq(override, nil)
end)

test("D20 attribute and skill checks preserve formatting", function()
    reset(base_cards())
    queue(12)
    eq(dispatch(".gm力量"),
        "<克莱恩>对【力量】进行检定：\nrd20(12) + 力量(5)\n= 17")
    queue(10)
    eq(dispatch(".gm格斗"),
        "<克莱恩>对【格斗】进行检定：\nrd20(10) + 力量(5) + 技能格斗(受训:+2)\n= 17")
end)

test("manual skill modifier, override and absolute level/attribute", function()
    reset(base_cards())
    queue(10)
    eq(dispatch(".gm格斗+2/教育"),
        "<克莱恩>对【格斗】进行检定：【手动】\n" ..
        "rd20(10) + 教育(7) + 技能格斗(卡片受训:+2 + 调整+2)\n= 21")
    queue(10)
    eq(dispatch(".gm力量5"),
        "<克莱恩>对【力量】进行检定：【手动】\nrd20(10) + 力量(5 手动指定)\n= 15")
    queue(10)
    eq(dispatch(".gm格斗3"),
        "<克莱恩>对【格斗】进行检定：【手动】\n" ..
        "rd20(10) + 力量(5) + 技能格斗(手动指定 等级3 进阶:+5)\n= 20")
end)

test("advantage/disadvantage families and Chinese prefixes", function()
    reset(base_cards())
    queue(4, 18)
    local text = dispatch(".gmb力量")
    contains(text, "<克莱恩>对【力量】进行检定：【奖励投】4/18→取高→18")
    contains(text, "rd20(18) + 力量(5)")
    contains(text, "= 23")
    queue(9, 3)
    text = dispatch(".gmp力量")
    contains(text, "<克莱恩>对【力量】进行检定：【惩罚投】9/3→取低→3")
    contains(text, "rd20(3) + 力量(5)")
    contains(text, "= 8")
    queue(4, 18)
    text = dispatch(".gm 优势 力量")
    contains(text, "【奖励投】4/18→取高→18")
    queue(9, 3)
    text = dispatch(".gm 劣势 力量")
    contains(text, "【惩罚投】9/3→取低→3")
    queue(4, 18)
    text = dispatch(".gm优势侦察")
    contains(text, "<克莱恩>对【侦察】进行检定：【奖励投】4/18→取高→18")
    contains(text, "rd20(18) + 灵感(6) + 技能侦察(受训:+2)")
    contains(text, "= 26")
end)

test("criticals, help, no target and excluded fields", function()
    reset(base_cards())
    queue(20)
    contains(dispatch(".gm力量"), "= 25\n『大成功！』命运的眷顾降临于你。")
    queue(1)
    contains(dispatch(".gm力量"), "= 6\n『大失败！』命运对你露出了恶意的微笑。")
    local help = dispatch(".gm help")
    contains(help, "【诡秘之主D20规则 - 帮助】v1.1.0")
    contains(help, ".gmri / .gminit")
    eq(dispatch(".gm"), "请指定技能或属性名称，如 .gm力量 或 .gm格斗")
    eq(dispatch(".gm血量"),
        '"血量" 是衍生属性或特殊字段，无法直接检定。\n请使用 .gm <技能/属性名>，如 .gm 力量 或 .gm 格斗')
end)

test("SC defaults, plain-number damage and writeback", function()
    reset(base_cards())
    queue(12, 2)
    local text = dispatch(".gmsc")
    eq(text,
        "<克莱恩>进行理智检定：\nrd20(12) vs 理智(15)\n" ..
        "12 ≤ 15，【理智检定成功】\n损失理智: 1 = 1\n理智变化: 15 → 14")
    eq(#H.writes, 1)
    eq(H.writes[1].name, "理智")
    eq(H.writes[1].value, 14)
    eq(H.cards["理智"], 14)
end)

test("SC explicit dice, fallback San and threshold warnings", function()
    reset(base_cards())
    queue(18, 4)
    local text = dispatch(".gmsc 1d2/1d4")
    contains(text, "18 > 15，【理智检定失败】")
    contains(text, "损失理智: 1d4 = 4")
    contains(text, "理智变化: 15 → 11")
    not_contains(text, "【半疯】")
    eq(H.writes[1].value, 11)

    reset({["意志"] = 6})
    queue(10, 2)
    text = dispatch(".gmsc 1/1d2")
    contains(text, "rd20(10) vs 理智(16)")
    contains(text, "理智变化: 16 → 15")
    eq(H.writes[1].value, 15)

    reset({["理智"] = 9})
    queue(18, 8)
    text = dispatch(".gmsc 1/8") -- fail, 9 -> 1: both true-mad and half-mad
    contains(text, "理智变化: 9 → 1")
    contains(text, "【真疯】")
    contains(text, "【半疯】")
    not_contains(text, "【失控】")

    reset({["理智"] = 3})
    queue(10, 2)
    text = dispatch(".gmsc 1/1d2")
    contains(text, "理智变化: 3 → 1")
    contains(text, "【真疯】")
    not_contains(text, "【半疯】")

    reset({["理智"] = 2})
    queue(10, 2)
    text = dispatch(".gmsc 1/1d2")
    contains(text, "理智变化: 2 → 0")
    contains(text, "【失控】")
    not_contains(text, "【真疯】")
    not_contains(text, "【半疯】")
end)

test("dice expression fallback and invalid input", function()
    reset(base_cards())
    local count, sides, total = api.roll_dice_expr("")
    eq(count, 1); eq(sides, 1); eq(total, 0)
    count, sides, total = api.roll_dice_expr("bad")
    eq(count, 1); eq(sides, 1); eq(total, 0)
    count, sides, total = api.roll_dice_expr("3")
    eq(count, 1); eq(sides, 1); eq(total, 3)
    queue(1, 4)
    count, sides, total = api.roll_dice_expr("2d4")
    eq(count, 2); eq(sides, 4); eq(total, 5)
end)

test("initiative appends group list and gminit lists/deletes/clears", function()
    reset(base_cards())
    queue(12)
    eq(dispatch(".gmri"), "<克莱恩>先攻检定：rd20(12) + 敏捷(4) = 16  已加入先攻列表")
    eq(H.group["guimi_init_list"], "克莱恩=16")
    queue(5)
    dispatch(".gmri")
    eq(H.group["guimi_init_list"], "克莱恩=16, 克莱恩=9")
    eq(dispatch(".gminit list"), "【先攻列表】\n1. 克莱恩=16\n2. 克莱恩=9")
    eq(dispatch(".gminit del 克莱恩"), "已移除: 克莱恩")
    eq(H.group["guimi_init_list"], "")
    eq(dispatch(".gminit clr"), "先攻列表已清除")
    eq(dispatch(".gminit"), "先攻列表为空")
    H.group["guimi_init_list"] = "甲=12,乙=8"
    eq(dispatch(".gminit del 丙"), "未找到: 丙")
end)

test("gmsn writes name and summarizes hp, spiritual, dex and san", function()
    reset(base_cards())
    local text = dispatch(".gmsn")
    eq(text, "克莱恩 hp12/20 灵性7 敏捷4 san15")
    local wrote_name = false
    for _, w in ipairs(H.writes) do
        if w.name == "姓名" and w.value == "克莱恩" then wrote_name = true end
    end
    eq(wrote_name, true, "gmsn should sync nickname to card name")
    eq(H.group["card#10001"], text)
end)

local passed, failed = 0, 0
for _, item in ipairs(tests) do
    local ok, err = xpcall(item.fn, debug.traceback)
    if ok then
        passed = passed + 1
        io.write("ok - " .. item.name .. "\n")
    else
        failed = failed + 1
        io.write("not ok - " .. item.name .. "\n" .. tostring(err) .. "\n")
    end
end
io.write(string.format("%d passed, %d failed\n", passed, failed))
if failed > 0 then os.exit(1) end
