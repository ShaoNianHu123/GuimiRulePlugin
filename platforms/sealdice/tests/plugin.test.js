'use strict';

// Offline regression tests for the SealDice port. They execute the real
// guimi_rule.js in a vm with a small hand-written SealDice stub; no SealDice
// installation is required. The stub follows the public API documented at
// https://docs.sealdice.com/advanced/js_example.html (cmdArgs.getArgN is
// whitespace-delimited and Math.random() is in [0, 1)).

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

const SOURCE_PATH = path.resolve(__dirname, '..', 'guimi_rule.js');
const SOURCE = fs.readFileSync(SOURCE_PATH, 'utf8');
const CONFIG_KEY_COUNT = 27;

function createHarness(options = {}) {
  const state = {
    ext: options.existingExt || null,
    random: [],
    vars: Object.assign({}, options.vars || {}),
    strings: Object.assign({}, options.strings || {}),
    format: Object.assign({}, options.format || {}),
    config: Object.assign({}, options.config || {}),
    replies: [],
    intSets: [],
    strSets: [],
    registered: [],
    configRegistrations: [],
    yaml: null,
  };

  const seal = {
    ext: {
      find(name) {
        return state.ext && state.ext.name === name ? state.ext : null;
      },
      new(name, author, version) {
        state.ext = { name, author, version, cmdMap: {} };
        return state.ext;
      },
      newCmdItemInfo() {
        return { name: '', help: '', solve: null };
      },
      newCmdExecuteResult(isSuccess) {
        return { isSuccess, showHelp: false };
      },
      register(ext) {
        state.registered.push(ext);
      },
      registerStringConfig(ext, key, value) {
        state.configRegistrations.push(key);
        if (!Object.prototype.hasOwnProperty.call(state.config, key)) {
          state.config[key] = value;
        }
      },
      getStringConfig(ext, key) {
        return state.config[key] === undefined ? '' : state.config[key];
      },
    },
    replyToSender(ctx, msg, text) {
      state.replies.push(String(text));
    },
    format(ctx, template) {
      const key = template.replace(/^\{|\}$/g, '');
      return Object.prototype.hasOwnProperty.call(state.format, key)
        ? String(state.format[key])
        : template;
    },
    vars: {
      intGet(ctx, key) {
        if (Object.prototype.hasOwnProperty.call(state.vars, key)) {
          return [Number(state.vars[key]), true];
        }
        return [0, false];
      },
      intSet(ctx, key, value) {
        state.vars[key] = Number(value);
        state.intSets.push([key, Number(value)]);
      },
      strGet(ctx, key) {
        if (Object.prototype.hasOwnProperty.call(state.strings, key)) {
          return [String(state.strings[key]), true];
        }
        return ['', false];
      },
      strSet(ctx, key, value) {
        state.strings[key] = String(value);
        state.strSets.push([key, String(value)]);
      },
    },
    gameSystem: {
      newTemplateByYaml(yaml) {
        state.yaml = yaml;
      },
    },
  };

  const sandbox = { seal, __state: state };
  const context = vm.createContext(sandbox);
  vm.runInContext(SOURCE, context, { filename: 'guimi_rule.js' });
  vm.runInContext(
    'Math.random = function () { return __state.random.length ? __state.random.shift() : 0.5; };',
    context,
  );

  const ctx = { player: { name: '克莱恩', userId: 'user-1' }, groupId: 'group-1' };

  function randomFor(sides, value) {
    return (value - 0.5) / sides;
  }

  const harness = {
    state,
    context,
    ctx,
    queue(...pairs) {
      state.random = pairs.map(([sides, value]) => randomFor(sides, value));
    },
    command(name, ...args) {
      const cmd = state.ext.cmdMap[name];
      assert.ok(cmd, `command ${name} is registered`);
      const before = state.replies.length;
      const cmdArgs = {
        command: name,
        args,
        getArgN(n) {
          return args[n - 1] === undefined ? '' : args[n - 1];
        },
      };
      const result = cmd.solve(ctx, {}, cmdArgs);
      return {
        result,
        reply: state.replies[before],
        replies: state.replies.slice(before),
      };
    },
    call(functionName, ...args) {
      return context[functionName](ctx, ...args);
    },
  };

  return harness;
}

function cardVars(extra = {}) {
  return Object.assign(
    {
      $m力量: 5,
      $m教育: 7,
      $m格斗: 1,
      $m敏捷: 4,
      $m意志: 6,
      $m灵感: 6,
      $m侦查: 1,
      $m理智: 15,
    },
    extra,
  );
}

test('new extension registers version 1.2.0, eight commands and 27 templates', () => {
  const h = createHarness();
  assert.equal(h.state.ext.name, 'GuimiRulePlugin');
  assert.equal(h.state.ext.author, '少年狐');
  assert.equal(h.state.ext.version, '1.2.0');
  assert.deepEqual(
    Object.keys(h.state.ext.cmdMap).sort(),
    ['gm', 'gmb', 'gminit', 'gmri', 'gmsc', 'gmst', 'gmp', '诡秘'].sort(),
  );
  assert.equal(h.state.registered.length, 1);
  assert.equal(h.state.configRegistrations.length, CONFIG_KEY_COUNT);
  assert.equal(new Set(h.state.configRegistrations).size, CONFIG_KEY_COUNT);
  assert.equal(h.state.config.T_D20_RESULT, '= {total}');
  assert.equal(h.state.config.T_SC_OUT_OF_CONTROL, '⚡ 你出现【失控征兆】，外表呈现途径的失控特征。');
  assert.ok(h.state.yaml.startsWith('alias:'));
  assert.ok(h.state.yaml.includes('力量:'));
  assert.ok(h.state.yaml.includes('灵性值:'));
});

test('reload reuses the existing extension, clears old commands and does not re-register', () => {
  const existingExt = {
    name: 'GuimiRulePlugin',
    author: '少年狐',
    version: '1.0.1',
    cmdMap: { stale: { name: 'stale' }, gm: { name: 'old-gm' } },
  };
  const h = createHarness({
    existingExt,
    config: { T_D20_RESULT: '自定义结果 {total}' },
  });
  assert.equal(h.state.ext, existingExt);
  assert.equal(h.state.registered.length, 0);
  assert.equal(h.state.ext.cmdMap.stale, undefined);
  assert.equal(Object.keys(h.state.ext.cmdMap).length, 8);
  assert.equal(h.state.configRegistrations.length, CONFIG_KEY_COUNT);
  assert.equal(h.state.config.T_D20_RESULT, '自定义结果 {total}');
});

test('v3 and v4 generated attributes keep their table, totals and v4 note', () => {
  const drawsFor3 = [];
  for (let i = 0; i < 10; i += 1) {
    drawsFor3.push([3, 2], [3, 1]);
  }
  const h = createHarness();
  h.queue(...drawsFor3);
  const v3 = h.context.generateAttrs();
  assert.equal(v3.str, 3);
  assert.equal(v3.luck, 3);
  assert.equal(v3.lingx, 3);
  assert.equal(v3.int1, 3);
  const text = h.context.formatAttrs(v3, false);
  assert.equal(
    text,
    '力量:3 体质:3 敏捷:3\n魅力:3 灵感:3 意志:3\n教育:3 幸运:3\n［21/24］',
  );
  const v4 = h.context.formatAttrs(v3, true);
  assert.equal(
    v4,
    '力量:3 体质:3 敏捷:3\n心灵:3 智力:3 灵感:3\n精神:3 意志:3 幸运:3\n［24/27］\n\n（4.0属性为测试内容，非最终版本）',
  );
  const output = h.command('诡秘', '4.0', '2');
  // getArgN(1) is "4.0": the trailing "2" is not passed to this handler by
  // SealDice, so a single set is generated. The command uses Math.random
  // directly; the harness fallback (0.5 => 2 on each d3, sum 4) is deterministic.
  assert.ok(output.reply.includes('（4.0属性为测试内容，非最终版本）'));
  assert.equal(output.reply.split('（4.0属性为测试内容，非最终版本）').length - 1, 1);
  assert.equal(output.reply.split('力量:4').length - 1, 1);
});

test('D20 attribute and skill checks format exactly as the port did', () => {
  const h = createHarness({ vars: cardVars() });
  h.queue([20, 12]);
  let result = h.call('doGMCheck', '力量', null);
  assert.equal(result, '<克莱恩>对【力量】进行检定：\nrd20(12) + 力量(5)\n= 17');

  h.queue([20, 10]);
  result = h.call('doGMCheck', '格斗', null);
  assert.equal(
    result,
    '<克莱恩>对【格斗】进行检定：\nrd20(10) + 力量(5) + 技能格斗(受训:+2)\n= 17',
  );
});

test('advantage and disadvantage take max/min and add the proper tag', () => {
  const h = createHarness({ vars: cardVars() });
  h.queue([20, 4], [20, 18]);
  const adv = h.call('performD20Check', '力量', '克莱恩', null, null, null, null, null, 'adv');
  assert.equal(
    adv,
    '<克莱恩>对【力量】进行检定：【奖励投】4/18→取高→18\nrd20(18) + 力量(5)\n= 23',
  );
  h.queue([20, 9], [20, 3]);
  const dis = h.call('performD20Check', '力量', '克莱恩', null, null, null, null, null, 'dis');
  assert.equal(
    dis,
    '<克莱恩>对【力量】进行检定：【惩罚投】9/3→取低→3\nrd20(3) + 力量(5)\n= 8',
  );
});

test('manual skill modifier, attribute override and absolute skill level', () => {
  const h = createHarness({ vars: cardVars() });
  h.queue([20, 10]);
  let result = h.call('doGMCheck', '格斗+2/教育', null);
  assert.equal(
    result,
    '<克莱恩>对【格斗】进行检定：【手动】\n'
      + 'rd20(10) + 教育(7) + 技能格斗(卡片受训:+2 + 调整+2)\n'
      + '= 21',
  );

  h.queue([20, 10]);
  result = h.call('doGMCheck', '力量5', null);
  assert.equal(
    result,
    '<克莱恩>对【力量】进行检定：【手动】\nrd20(10) + 力量(5 手动指定)\n= 15',
  );

  h.queue([20, 10]);
  result = h.call('doGMCheck', '格斗3', null);
  assert.equal(
    result,
    '<克莱恩>对【格斗】进行检定：【手动】\n'
      + 'rd20(10) + 力量(5) + 技能格斗(手动指定 等级3 进阶:+5)\n'
      + '= 20',
  );
});

test('critical success/failure, help and excluded fields', () => {
  const h = createHarness({ vars: cardVars() });
  h.queue([20, 20]);
  assert.ok(h.call('doGMCheck', '力量', null).endsWith('= 25\n『大成功！』命运的眷顾降临于你。'));
  h.queue([20, 1]);
  assert.ok(h.call('doGMCheck', '力量', null).endsWith('= 6\n『大失败！』命运对你露出了恶意的微笑。'));

  const help = h.command('gm', 'help');
  assert.ok(help.reply.startsWith('【诡秘之主D20规则 - 帮助】'));
  assert.ok(help.reply.includes('.gmst <属性> <值>'));

  const noArg = h.command('gm');
  assert.equal(noArg.reply, '请指定技能或属性名称，如 .gm力量 或 .gm格斗');
  const excluded = h.call('doGMCheck', '血量', null);
  assert.equal(
    excluded,
    '"血量" 是衍生属性或特殊字段，无法直接检定。\n请使用 .gm <技能/属性名>，如 .gm 力量 或 .gm 格斗',
  );
  assert.equal(h.state.replies.length, 2);
});

test('SealDice command argument splitting and the JS skill alias behavior are preserved', () => {
  const h = createHarness({ vars: cardVars() });
  // getArgN() returns only the first whitespace-delimited token. The dotted
  // "优势力量" form works; the help-text style ".gm 优势 力量" reaches
  // handleAdvDis with just "优势" and therefore reports no target. This is a
  // pre-existing host-contract quirk, intentionally unchanged in 1.2.0.
  h.queue([20, 4], [20, 18]);
  const noSpace = h.command('gm', '优势力量');
  assert.ok(noSpace.reply.includes('【奖励投】4/18→取高→18'));
  assert.ok(noSpace.reply.includes('= 23'));

  const withSpace = h.command('gm', '优势', '力量');
  assert.equal(withSpace.reply, '请指定技能或属性名称，如 .gm 优势 力量');
  assert.equal(h.state.random.length, 0);

  // JS has no skill alias fallback: only $m侦察 is consulted for 侦察, so
  // the card's 侦查 rank is not read. Python and Lua resolve this alias.
  h.queue([20, 10]);
  const alias = h.call('doGMCheck', '侦察', null);
  assert.equal(
    alias,
    '<克莱恩>对【侦察】进行检定：\nrd20(10) + 灵感(6) + 技能侦察(未受训:-4)\n= 12',
  );
});

test('SC writes back San and applies JS-only <=4 out-of-control warning', () => {
  const h = createHarness({ vars: cardVars() });
  h.queue([20, 12]);
  let result = h.call('doSCCheck', '', '');
  assert.equal(
    result,
    '<克莱恩>进行理智检定：\nrd20(12) vs 理智(15)\n'
      + '12 ≤ 15，【理智检定成功】\n损失理智: 1 = 1\n理智变化: 15 → 14',
  );
  assert.deepEqual(h.state.intSets, [['$m理智', 14]]);

  h.state.intSets.length = 0;
  h.state.vars.$m理智 = 15;
  h.queue([20, 18], [4, 4]);
  result = h.call('doSCCheck', '1d2', '1d4');
  assert.ok(result.includes('18 > 15，【理智检定失败】'));
  assert.ok(result.includes('损失理智: 1d4 = 4'));
  assert.ok(result.includes('理智变化: 15 → 11'));
  assert.deepEqual(h.state.intSets, [['$m理智', 11]]);
  assert.ok(!result.includes('半疯'));

  h.state.intSets.length = 0;
  h.state.vars.$m理智 = 5;
  h.queue([20, 18], [2, 2]);
  result = h.call('doSCCheck', '1', '1d2');
  assert.ok(result.includes('理智变化: 5 → 3'));
  assert.ok(result.includes('⚡ 你出现【失控征兆】，外表呈现途径的失控特征。'));
  assert.ok(!result.includes('【真疯】'));
  assert.ok(!result.includes('【半疯】'));
  assert.deepEqual(h.state.intSets, [['$m理智', 3]]);
});

test('SC threshold messages are independent and fallback San is 10+will', () => {
  const h = createHarness({ vars: { $m意志: 6 } });
  h.queue([20, 10], [2, 2]);
  const result = h.call('doSCCheck', '1', '1d2');
  assert.ok(result.includes('rd20(10) vs 理智(16)'));
  assert.ok(result.includes('理智变化: 16 → 15'));
  assert.deepEqual(h.state.intSets, [['$m理智', 15]]);

  h.state.vars.$m理智 = 9;
  h.state.intSets.length = 0;
  h.queue([20, 18], [4, 2]);
  const half = h.call('doSCCheck', '1', '1d4');
  assert.ok(half.includes('损失理智: 1d4 = 2'));
  assert.ok(half.includes('理智变化: 9 → 7'));
  assert.ok(half.includes('⚠ 你已陷入【半疯】状态，获得随机疯狂倾向。'));
  assert.ok(!half.includes('失控征兆'));

  h.state.vars.$m理智 = 3;
  h.state.intSets.length = 0;
  h.queue([20, 18], [4, 2]);
  const trueMad = h.call('doSCCheck', '1', '1d4');
  assert.ok(trueMad.includes('理智变化: 3 → 1'));
  assert.ok(trueMad.includes('⚠⚠ 你已陷入【真疯】状态，难以沟通。'));

  h.state.vars.$m理智 = 2;
  h.state.intSets.length = 0;
  h.queue([20, 18], [4, 2]);
  const lost = h.call('doSCCheck', '1', '1d4');
  assert.ok(lost.includes('理智变化: 2 → 0'));
  assert.ok(lost.includes('☠ 理智归零，你已【失控】！'));
  assert.ok(!lost.includes('【真疯】'));
  assert.ok(!lost.includes('【半疯】'));
});

test('initiative, list management and gmst write through SealDice vars', () => {
  const h = createHarness({ vars: cardVars() });
  h.queue([20, 12]);
  let result = h.call('doRiCheck');
  assert.equal(result, '<克莱恩>先攻检定：rd20(12) + 敏捷(4) = 16  已加入先攻列表');
  assert.deepEqual(h.state.strSets, [['$g先攻列表', '克莱恩=16']]);
  assert.equal(h.call('doInitManage', ''), '【先攻列表】\n1. 克莱恩=16');

  h.state.strings.$g先攻列表 = '甲=12, 克莱恩=16, 乙=9';
  assert.equal(h.call('doInitManage', 'del 克莱恩'), '已移除: 克莱恩');
  assert.equal(h.state.strings.$g先攻列表, '甲=12, 乙=9');
  assert.equal(h.call('doInitManage', 'del 不存在'), '未找到: 不存在');
  assert.equal(h.call('doInitManage', 'clr'), '先攻列表已清除');
  assert.equal(h.state.strings.$g先攻列表, '');
  assert.equal(h.call('doInitManage', 'list'), '先攻列表为空');

  h.queue([20, 12]);
  result = h.call('doRiCheck');
  assert.equal(result, '<克莱恩>先攻检定：rd20(12) + 敏捷(4) = 16  已加入先攻列表');
  assert.equal(h.state.strings.$g先攻列表, '克莱恩=16');

  const h2 = createHarness();
  let out = h2.command('gmst', '力量', '5');
  assert.equal(out.reply, '已设置 力量 = 5');
  assert.equal(h2.state.vars.$m力量, 5);
  out = h2.command('gmst', '力量');
  assert.equal(out.reply, '力量 = 5');
  out = h2.command('gmst', '力量7体质6');
  assert.equal(out.reply, '已录入 2 项：力量=7 体质=6');
  assert.equal(h2.state.vars.$m力量, 7);
  assert.equal(h2.state.vars.$m体质, 6);
  out = h2.command('gmst', '血量', '20');
  assert.equal(out.reply, '已设置 血量 = 20');
  assert.equal(h2.state.vars.$m血量上限, 20);
  h2.state.vars.$m血量上限 = 30;
  out = h2.command('gmst', '血量', '10');
  assert.equal(out.reply, '已设置 血量 = 10');
  assert.equal(h2.state.vars.$m血量上限, 30);
});

test('.诡秘 generation commands and help result objects are preserved', () => {
  const h = createHarness({ vars: cardVars() });
  const help = h.command('诡秘', 'help');
  assert.equal(help.result.showHelp, true);
  assert.equal(help.reply, undefined);

  const zero = h.command('诡秘', '0');
  assert.equal(zero.reply, '参数错误');
  const tooMany = h.command('诡秘', '11');
  assert.equal(
    tooMany.reply,
    '"你应该去向伟大的宿命之环祈祷，这要观察的【命运】也太多了，我没这么大能耐。"',
  );

  // Queue 20 d3 draws (two per generated attribute). The deterministic
  // fallback (0.5) yields 2 per roll, i.e. 4 per attribute, total 32/36.
  const out = h.command('诡秘', '4.0', '1');
  assert.ok(out.reply.startsWith('<克莱恩>命运的馈赠在暗处已标注好了价码：\n\n'));
  assert.ok(out.reply.includes('力量:4 体质:4 敏捷:4'));
  assert.ok(out.reply.includes('［32/36］'));
});
