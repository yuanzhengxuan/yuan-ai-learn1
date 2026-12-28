/* =====================================================================
   AI 知识闯关学习小程序 · 漫画风原型脚本（v0.7 清爽校园漫画风）
   1) 三人角色组：阿蛋（学伴）/ 鸭梨（压力与提醒）/ 橡皮（纠错），内联 SVG
   2) 手绘风图标：<i class="ic" data-icon="back"></i>
   3) 拟声词爆炸框：<div class="burst" data-text="叮！" data-tone="green"></div>
   4) 漫画小插图：<div class="comic" data-comic="steps|gen|empty|stack"></div>
   5) 手机外壳：<div class="screen" data-nav="home|sub|none" data-title="…" data-tab="home|me|none">
   6) 画布等比缩放：一行三列、响应式
   ===================================================================== */
(function () {
  'use strict';
  var INK = '#23211D', BODY = '#FFFDF4', MOUTH = '#8B2F2F', DROP = '#A6D4FF', BAND = '#F9CBA6', BLUSH = '#FFB4A8',
      YELLOW = '#FFD43B', ORANGE = '#FF8A3D', PEAR = '#BFE08A', PINK = '#FF9DB0';
  var VIEW = '-6 -14 212 224';
  var OPEN = '<svg viewBox="' + VIEW + '" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">';
  var FONT = 'MiSans, HarmonyOS Sans SC, PingFang SC, Microsoft YaHei, sans-serif';

  /* ---------- 画笔小工具 ---------- */
  function S(d, w) { return '<path d="' + d + '" fill="none" stroke="' + INK + '" stroke-width="' + (w || 5.5) + '" stroke-linecap="round" stroke-linejoin="round"/>'; }
  function DOT(x, y, r) { r = r || 7; return '<circle cx="' + x + '" cy="' + y + '" r="' + r + '" fill="' + INK + '"/><circle cx="' + (x + r * .37) + '" cy="' + (y - r * .37) + '" r="' + (r * .33).toFixed(1) + '" fill="#fff"/>'; }
  function HAND(x, y) { return '<circle cx="' + x + '" cy="' + y + '" r="7" fill="' + BODY + '" stroke="' + INK + '" stroke-width="4"/>'; }
  function ARM(d) { return '<path d="' + d + '" fill="none" stroke="' + INK + '" stroke-width="6" stroke-linecap="round"/>'; }
  function drop(x, y, s) { s = s || 1; return '<path d="M' + x + ' ' + y + 'q' + (11 * s) + ' ' + (15 * s) + ' 0 ' + (22 * s) + 'q' + (-11 * s) + ' ' + (-7 * s) + ' 0 ' + (-22 * s) + 'z" fill="' + DROP + '" stroke="' + INK + '" stroke-width="3.5" stroke-linejoin="round"/>'; }
  function blush(x1, x2, y) { return '<g fill="' + BLUSH + '" opacity=".85"><ellipse cx="' + x1 + '" cy="' + y + '" rx="10" ry="5.5"/><ellipse cx="' + x2 + '" cy="' + y + '" rx="10" ry="5.5"/></g>'; }
  function spark(d1, d2) { return '<g fill="' + YELLOW + '" stroke="' + INK + '" stroke-width="3" stroke-linejoin="round"><path d="' + d1 + '"/><path d="' + d2 + '"/></g>'; }

  /* =====================================================================
     阿蛋 · 学伴：走主流程（输入、生成、答对、通关、空态、失败）
     ===================================================================== */
  var EGG = 'M100 14C138 14 170 64 170 120C170 162 140 186 100 186C60 186 30 162 30 120C30 64 62 14 100 14Z';
  var A_IDLE = ARM('M31 132q-16 4-20 15') + HAND(10, 148) + ARM('M169 132q16 4 20 15') + HAND(190, 148);
  var A_UP = ARM('M42 90q-18-10-22-26') + HAND(19, 62) + ARM('M158 90q18-10 22-26') + HAND(181, 62);
  var A_SHRUG = ARM('M30 124q-18-2-25-13') + HAND(4, 110) + ARM('M170 124q18-2 25-13') + HAND(196, 110);
  var A_THINK = ARM('M31 132q-16 4-20 15') + HAND(10, 148) + ARM('M169 140q4 14-14 22q-10 4-20 0') + HAND(134, 162);

  var B_IDLE = S('M58 84q12-8 24-2M118 82q12-6 24 2', 5);
  var B_UP = S('M56 74q12-11 25-5M119 69q13-6 25 5', 5);
  var B_SAD = S('M58 92q12-13 24-7M118 85q12-6 24 7', 5);
  var B_THINK = S('M58 84q12-8 24-2M115 74q14-5 27 4', 5);
  var E_ARC = S('M62 106q10-15 20 0M118 106q10-15 20 0');
  var E_X = S('M64 97l16 16M80 97l-16 16M120 97l16 16M136 97l-16 16');
  var E_WINK = S('M62 106q10-15 20 0') + S('M118 105q10 9 20 0');
  var E_PANIC = '<g fill="#fff" stroke="' + INK + '" stroke-width="4"><circle cx="72" cy="104" r="14"/><circle cx="128" cy="104" r="14"/></g><circle cx="76" cy="100" r="4.6" fill="' + INK + '"/><circle cx="124" cy="100" r="4.6" fill="' + INK + '"/>';
  var M_SMILE = S('M84 136q16 14 32 0');
  var M_FLAT = S('M86 140h28');
  var M_WAVE = S('M78 144q8-9 15 0t15 0t15 0');
  var M_SMIRK = S('M84 140q16 10 30-4');
  var M_GRIN = '<path d="M74 130q26 40 52 0z" fill="' + MOUTH + '" stroke="' + INK + '" stroke-width="5.5" stroke-linejoin="round"/><path d="M88 151q12 10 24 0z" fill="#FF8F86"/>';
  var M_O = '<ellipse cx="100" cy="144" rx="10" ry="13" fill="' + MOUTH + '" stroke="' + INK + '" stroke-width="5.5"/>';
  var TEARS = drop(56, 112, .8) + drop(155, 112, .8);
  var SWEAT = drop(172, 54);
  var THOUGHT = '<path d="M140 26q-6-14 10-14q6-12 22-8q16-6 18 10q10 8-2 14q-8 8-20 3q-16 6-22-2z" fill="#fff" stroke="' + INK + '" stroke-width="3.5" stroke-linejoin="round"/><text x="165" y="23" text-anchor="middle" font-family="' + FONT + '" font-size="24" fill="' + INK + '">…</text><circle cx="137" cy="34" r="4.5" fill="#fff" stroke="' + INK + '" stroke-width="3"/><circle cx="130" cy="44" r="3" fill="#fff" stroke="' + INK + '" stroke-width="2.5"/>';
  var SPARK_E = spark('M22 36l4 10 10 4-10 4-4 10-4-10-10-4 10-4z', 'M180 116l3 8 8 3-8 3-3 8-3-8-8-3 8-3z');
  var LINES = '<g stroke="' + INK + '" stroke-width="4" stroke-linecap="round"><path d="M4 78l18 5M0 106l20 0M4 134l18-5M196 78l-18 5M200 106l-20 0M196 134l-18-5"/></g>';

  var DAN = {
    idle:  { brow: B_IDLE,  eye: DOT(72, 104) + DOT(128, 104),   mouth: M_SMILE, arm: A_IDLE },
    think: { brow: B_THINK, eye: DOT(76, 98) + DOT(132, 98),     mouth: M_SMIRK, arm: A_THINK, behind: THOUGHT },
    happy: { brow: B_UP,    eye: E_ARC,                         mouth: M_GRIN,  arm: A_UP },
    ouch:  { brow: B_SAD,   eye: E_X,                           mouth: M_WAVE,  arm: A_UP, extra: TEARS },
    cheer: { brow: B_UP,    eye: E_WINK,                        mouth: M_GRIN,  arm: A_UP, behind: SPARK_E },
    panic: { brow: B_UP,    eye: E_PANIC,                       mouth: M_O,     arm: A_UP, behind: LINES, extra: SWEAT },
    shrug: { brow: B_SAD,   eye: DOT(72, 104) + DOT(128, 104),   mouth: M_FLAT,  arm: A_SHRUG }
  };

  function eggInner(mood) {
    var f = DAN[mood] || DAN.idle;
    return '<ellipse cx="100" cy="198" rx="54" ry="5" fill="rgba(35,33,29,.14)"/>' +
      (f.behind || '') +
      '<path d="' + EGG + '" fill="' + BODY + '" stroke="' + INK + '" stroke-width="6" stroke-linejoin="round"/>' +
      S('M82 186q-3 10 6 10M118 186q3 10-6 10', 6) +
      f.arm +
      S('M120 20l5 9-7 6 6 9', 3.5) +
      '<g transform="rotate(-22 122 32)"><rect x="101" y="25" width="42" height="14" rx="7" fill="' + BAND + '" stroke="' + INK + '" stroke-width="3.5"/>' +
      '<g fill="' + INK + '" opacity=".3"><circle cx="113" cy="32" r="1.4"/><circle cx="122" cy="32" r="1.4"/><circle cx="131" cy="32" r="1.4"/></g></g>' +
      blush(54, 146, 127) + f.brow + f.eye + f.mouth + (f.extra || '');
  }
  function egg(mood) { return OPEN + eggInner(mood) + '</svg>'; }
  /* 把阿蛋按比例放进漫画格：cx / cy 为身体中心 */
  function eggAt(cx, cy, s, mood) { return '<g transform="translate(' + (cx - 100 * s).toFixed(1) + ' ' + (cy - 105 * s).toFixed(1) + ') scale(' + s + ')">' + eggInner(mood) + '</g>'; }

  /* =====================================================================
     鸭梨 · 压力与提醒：额度用尽、待复习、薄弱点、重排
     ===================================================================== */
  var D_WING = {
    idle:   ARM('M40 134q-16 6-18 20') + HAND(22, 156) + ARM('M160 134q16 6 18 20') + HAND(178, 156),
    press:  ARM('M48 104q-22-8-26-26') + HAND(20, 76) + ARM('M152 104q22-8 26-26') + HAND(180, 76),
    relief: ARM('M48 106q-22-10-26-28') + HAND(20, 76) + ARM('M152 106q22-10 26-28') + HAND(180, 76),
    shrug:  ARM('M40 128q-20-4-28-16') + HAND(10, 112) + ARM('M160 128q20-4 28-16') + HAND(190, 112)
  };
  var D_BROW = {
    idle:   S('M70 54q9-6 18-1M112 53q9-5 18 1', 5),
    press:  S('M70 60q9-11 18-6M112 54q9-5 18 6', 5),
    relief: S('M68 50q10-9 20-4M112 46q10-5 20 4', 5),
    shrug:  S('M70 58q9-5 18-2M112 56q9-3 18 2', 5)
  };
  var D_EYE = {
    idle:   DOT(80, 68, 6) + DOT(120, 68, 6),
    press:  '<g fill="#fff" stroke="' + INK + '" stroke-width="3.5"><circle cx="80" cy="68" r="11"/><circle cx="120" cy="68" r="11"/></g><circle cx="82" cy="65" r="3.8" fill="' + INK + '"/><circle cx="118" cy="65" r="3.8" fill="' + INK + '"/>',
    relief: S('M70 70q10-13 20 0M110 70q10-13 20 0'),
    shrug:  DOT(80, 68, 6) + DOT(120, 68, 6)
  };
  var D_BEAK = {
    idle:   '<ellipse cx="100" cy="88" rx="17" ry="8.5" fill="' + ORANGE + '" stroke="' + INK + '" stroke-width="4"/>' + S('M84 88h32', 2.5),
    press:  '<ellipse cx="100" cy="91" rx="16" ry="12" fill="' + ORANGE + '" stroke="' + INK + '" stroke-width="4"/><ellipse cx="100" cy="95" rx="8" ry="4" fill="' + MOUTH + '"/>',
    relief: '<path d="M82 84q18 16 36 0q-8 15-18 15t-18-15z" fill="' + ORANGE + '" stroke="' + INK + '" stroke-width="4" stroke-linejoin="round"/>',
    shrug:  '<ellipse cx="100" cy="88" rx="14" ry="6" fill="' + ORANGE + '" stroke="' + INK + '" stroke-width="4"/>'
  };
  var D_EXTRA = {
    idle: '', relief: spark('M64 -2l3 8 8 3-8 3-3 8-3-8-8-3 8-3z', 'M140 6l2.5 7 7 2.5-7 2.5-2.5 7-2.5-7-7-2.5 7-2.5z'),
    press: drop(160, 44) + drop(34, 52, .7) + S('M80 54q20 8 40 0', 3),
    shrug: ''
  };

  function duck(mood) {
    var m = D_BEAK[mood] ? mood : 'idle';
    var pearT = m === 'relief' ? ' transform="translate(0 -16)"' : m === 'press' ? ' transform="rotate(10 100 30)"' : '';
    return OPEN +
      '<ellipse cx="100" cy="199" rx="56" ry="5" fill="rgba(35,33,29,.14)"/>' +
      '<path d="M80 182l-7 12h15zM120 182l7 12h-15z" fill="' + ORANGE + '" stroke="' + INK + '" stroke-width="4" stroke-linejoin="round"/>' +
      '<ellipse cx="100" cy="128" rx="62" ry="54" fill="' + YELLOW + '" stroke="' + INK + '" stroke-width="6"/>' +
      '<circle cx="100" cy="74" r="40" fill="' + YELLOW + '" stroke="' + INK + '" stroke-width="6"/>' +
      D_WING[m] +
      '<g' + pearT + '><path d="M100 8c-9 0-13 9-9 16c-13 5-12 25 9 25s22-20 9-25c4-7 0-16-9-16z" fill="' + PEAR + '" stroke="' + INK + '" stroke-width="4.5" stroke-linejoin="round"/>' + S('M100 8q2-6 8-6', 3.5) + '</g>' +
      blush(66, 134, 82) + D_BROW[m] + D_EYE[m] + D_BEAK[m] + D_EXTRA[m] +
      '</svg>';
  }

  /* =====================================================================
     橡皮 · 纠错：答错解析、错题本、校验错误、举报
     ===================================================================== */
  var E_ARM = {
    idle: ARM('M40 124q-16 6-18 18') + HAND(21, 143) + ARM('M160 124q16 6 18 18') + HAND(179, 143),
    fix:  ARM('M42 132q-20 8-18 28') + HAND(23, 161) + ARM('M158 132q20 8 18 28') + HAND(177, 161),
    symp: ARM('M40 124q-16 6-18 18') + HAND(21, 143) + ARM('M160 124q16 6 18 18') + HAND(179, 143),
    cheer: ARM('M46 98q-20-10-24-28') + HAND(21, 68) + ARM('M154 98q20-10 24-28') + HAND(179, 68)
  };
  var E_BROW = {
    idle:  S('M68 63q9-6 18-1M114 62q9-5 18 1', 5),
    fix:   S('M66 61q10 1 20 9M114 70q10-8 20-9', 5),
    symp:  S('M66 67q9-11 20-6M114 61q11-5 20 6', 5),
    cheer: S('M66 59q10-10 20-4M114 55q10-6 20 4', 5)
  };
  var E_EYE = {
    idle:  DOT(78, 77, 6) + DOT(122, 77, 6),
    fix:   DOT(78, 78, 6.5) + DOT(122, 78, 6.5),
    symp:  DOT(78, 78, 6) + DOT(122, 78, 6),
    cheer: S('M68 79q10-13 20 0M112 79q10-13 20 0')
  };
  var E_MOUTH = {
    idle:  S('M88 84q12 8 24 0'),
    fix:   '<ellipse cx="100" cy="87" rx="6.5" ry="4.5" fill="' + MOUTH + '" stroke="' + INK + '" stroke-width="4"/>',
    symp:  S('M84 88q8-7 16 0t16 0'),
    cheer: '<path d="M86 82q14 17 28 0z" fill="' + MOUTH + '" stroke="' + INK + '" stroke-width="4.5" stroke-linejoin="round"/>'
  };
  var CRUMB_BASE = '<g fill="' + PINK + '" stroke="' + INK + '" stroke-width="2"><circle cx="26" cy="182" r="3"/><circle cx="36" cy="188" r="2.2"/><circle cx="176" cy="184" r="2.6"/></g>';
  var CRUMB = {
    idle: CRUMB_BASE,
    fix: CRUMB_BASE + '<g fill="' + PINK + '" stroke="' + INK + '" stroke-width="2"><circle cx="12" cy="150" r="3"/><circle cx="188" cy="148" r="2.6"/><circle cx="24" cy="66" r="2.2"/><circle cx="178" cy="62" r="2.4"/></g>',
    symp: CRUMB_BASE,
    cheer: CRUMB_BASE
  };
  var E_EXTRA = {
    idle: '', symp: drop(160, 46) + drop(62, 84, .55),
    fix: S('M16 92q-10 14 0 28M184 92q10 14 0 28', 3.5),
    cheer: spark('M18 30l3 8 8 3-8 3-3 8-3-8-8-3 8-3z', 'M184 100l2.5 7 7 2.5-7 2.5-2.5 7-2.5-7-7-2.5 7-2.5z')
  };

  function eraser(mood) {
    var m = E_MOUTH[mood] ? mood : 'idle';
    return OPEN +
      '<ellipse cx="100" cy="199" rx="62" ry="5" fill="rgba(35,33,29,.14)"/>' +
      CRUMB[m] +
      S('M84 170q-3 10 6 10M116 170q3 10-6 10', 6) +
      '<rect x="42" y="58" width="116" height="112" rx="20" fill="' + PINK + '" stroke="' + INK + '" stroke-width="6"/>' +
      '<path d="M42 150q7 0 7 7q7 0 7 7q0 6-14 6z" fill="#fff" stroke="' + INK + '" stroke-width="3" stroke-linejoin="round"/>' +
      '<path d="M62 58h76q20 0 20 20v46H42V78q0-20 20-20z" fill="#fff" stroke="' + INK + '" stroke-width="6" stroke-linejoin="round"/>' +
      E_ARM[m] + S('M42 98h116', 3) +
      blush(64, 136, 70) + E_BROW[m] + E_EYE[m] + E_MOUTH[m] + E_EXTRA[m] +
      '</svg>';
  }

  var CAST = { dan: egg, li: duck, pi: eraser };

  /* =====================================================================
     手绘风图标
     ===================================================================== */
  var ICONS = {
    back: '<path d="M15 5l-7 7 7 7"/>',
    chevron: '<path d="M9 5l7 7-7 7"/>',
    close: '<path d="M6 6l12 12M18 6L6 18"/>',
    more: '<circle cx="5" cy="12" r="1.7" fill="currentColor" stroke="none"/><circle cx="12" cy="12" r="1.7" fill="currentColor" stroke="none"/><circle cx="19" cy="12" r="1.7" fill="currentColor" stroke="none"/>',
    target: '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="2.8" fill="currentColor" stroke="none"/>',
    share: '<path d="M12 15V4M8 8l4-4 4 4"/><path d="M5 13v7h14v-7"/>',
    link: '<path d="M10 14a4 4 0 0 1 0-5.7l2.3-2.3a4 4 0 0 1 5.7 5.7L16.6 12"/><path d="M14 10a4 4 0 0 1 0 5.7l-2.3 2.3a4 4 0 0 1-5.7-5.7L7.4 12"/>',
    doc: '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4M9 12h6M9 16h6"/>',
    video: '<rect x="3" y="6" width="18" height="12" rx="3"/><path d="M10 9.5l5 2.5-5 2.5z" fill="currentColor"/>',
    text: '<path d="M5 7h14M5 12h14M5 17h9"/>',
    search: '<circle cx="10.5" cy="10.5" r="6"/><path d="M15 15l5 5"/>',
    flag: '<path d="M5 21V4"/><path d="M5 4h13l-3 4 3 4H5z" fill="#FFD43B"/>',
    user: '<circle cx="12" cy="8.5" r="4" fill="#FFFDF4"/><path d="M4 21c0-4.5 3.5-7 8-7s8 2.5 8 7" fill="#FFFDF4"/>',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    check: '<path d="M4 12.5l5 5L20 6.5"/>',
    cross: '<path d="M6 6l12 12M18 6L6 18"/>',
    gift: '<rect x="4" y="10" width="16" height="11" rx="2"/><path d="M12 10v11M4 14h16"/><path d="M12 10c-2-4-7-4-7-1s5 1 7 1zM12 10c2-4 7-4 7-1s-5 1-7 1z"/>',
    play: '<path d="M7 5l12 7-12 7z"/>',
    bell: '<path d="M6 17h12l-1.5-3V10a4.5 4.5 0 0 0-9 0v4z"/><path d="M10 20a2 2 0 0 0 4 0"/>',
    refresh: '<path d="M20 12a8 8 0 1 1-2.3-5.7"/><path d="M20 4v5h-5"/>',
    warn: '<path d="M12 3l10 18H2z"/><path d="M12 10v5M12 18v.4"/>',
    info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.4"/>',
    lock: '<rect x="5" y="10" width="14" height="11" rx="2.5"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/>',
    star: '<path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z"/>',
    download: '<path d="M12 4v11M7 10l5 5 5-5M5 20h14"/>',
    chat: '<path d="M4 5h16v11H9l-5 4z"/>',
    record: '<path d="M6 4h12v16H6z"/><path d="M9 8h6M9 12h6M9 16h4"/>',
    chart: '<path d="M4 20h16"/><path d="M6 16v-4M11 16V7M16 16v-6"/>',
    erase: '<path d="M4 15l8-9 7 6-8 9H7z"/><path d="M4 21h16"/>',
    fire: '<path d="M12 3c1 4 5 5 5 10a5 5 0 0 1-10 0c0-2 1-3 2-5 0 2 1 3 2 3 0-3-1-5 1-8z"/>',
    ad: '<rect x="3" y="5" width="18" height="14" rx="3"/><path d="M10 9l5 3-5 3z" fill="currentColor"/>',
    heat: '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
    /* v0.7 新增 */
    trophy: '<path d="M7 4h10v5a5 5 0 0 1-10 0z"/><path d="M7 6H4.5a2.5 2.5 0 0 0 3 4.5M17 6h2.5a2.5 2.5 0 0 1-3 4.5M12 14v3M8.5 20h7M10 17h4"/>',
    medal: '<circle cx="12" cy="14.5" r="5"/><path d="M9 3.5l2 6M15 3.5l-2 6M10.3 14.5l1.2 1.2 2.2-2.6"/>',
    bulb: '<path d="M9.5 18h5M10.3 21h3.4M8 13a5.5 5.5 0 1 1 8 0c-.9.9-1.3 1.7-1.3 3H9.3c0-1.3-.4-2.1-1.3-3z"/><path d="M12 2.5V4M4.5 6l1.2 1M19.5 6l-1.2 1"/>',
    calendar: '<rect x="4" y="5" width="16" height="15" rx="3"/><path d="M4 10.5h16M8 3v4M16 3v4M8 14.5h.5M12 14.5h.5M16 14.5h.5"/>',
    crown: '<path d="M3.5 9l4.5 3 4-6 4 6 4.5-3-1.8 9.5a1.5 1.5 0 0 1-1.5 1.2H6.8a1.5 1.5 0 0 1-1.5-1.2z"/>',
    book: '<path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v15H6.5A2.5 2.5 0 0 0 4 20.5zM20 18H6.5A2.5 2.5 0 0 0 4 20.5M8 7.5h8M8 11h5"/>',
    thunder: '<path d="M13 3L5 13.5h6L10.5 21 19 10h-6z"/>',
    sparkle: '<path d="M11 3l1.6 4.6L17 9.2l-4.4 1.6L11 15.4 9.4 10.8 5 9.2l4.4-1.6zM18.3 15.5l.7 2 2 .7-2 .7-.7 2-.7-2-2-.7 2-.7z"/>',
    arrow: '<path d="M5 12h13M13 6l6 6-6 6"/>',
    image: '<rect x="3.5" y="5" width="17" height="14" rx="3"/><circle cx="8.5" cy="10" r="1.6"/><path d="M4.5 17l4.5-4.5 4 4 3-3 3.5 3.5"/>',
    edit: '<path d="M4 20h16M5 16.5V20h3.5L19 9.5a2.1 2.1 0 0 0-3-3zM13.5 6.5l3 3"/>',
    trash: '<path d="M5 7h14M9.5 7V4.5h5V7M7 7l1 13h8l1-13M10 11v5M14 11v5"/>',
    shield: '<path d="M12 3l7 3v5.5c0 4.5-3 7.5-7 9.5-4-2-7-5-7-9.5V6z"/><path d="M9 12l2 2 4-4.5"/>',
    help: '<circle cx="12" cy="12" r="8.5"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.8.4-1 .9-1 1.7M12 16.3v.5"/>',
    bookmark: '<path d="M7 3.5h10V21l-5-3.5L7 21z"/>',
    thumb: '<path d="M7 11v9H4v-9zM7 11l3.5-6.5A1.8 1.8 0 0 1 13.6 6l-.9 3.5H19a1.6 1.6 0 0 1 1.6 2l-1.5 6.5A2 2 0 0 1 17.1 20H7"/>',
    coin: '<circle cx="12" cy="12" r="8"/><path d="M9 8l3 3 3-3M12 11v6M9.5 13.5h5M9.5 15.5h5"/>'
  };
  function icon(name) {
    return '<svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + (ICONS[name] || '') + '</svg>';
  }
  function iconEl(name, cls) { return '<i class="ic' + (cls ? ' ' + cls : '') + '" data-icon="' + name + '">' + icon(name) + '</i>'; }

  /* =====================================================================
     爆炸框（拟声词）
     ===================================================================== */
  var TONE = { green: '#2EAD63', red: '#E8452F', yellow: '#FFD43B', blue: '#2F6BDE', purple: '#7B5BE6', ink: '#23211D' };
  function burst(text, tone, lines) {
    tone = tone || 'green';
    var fill = TONE[tone] || TONE.green, txt = tone === 'yellow' ? INK : '#fff';
    var n = 14, pts = '', sp = '', i, a, r;
    for (i = 0; i < n * 2; i++) {
      a = Math.PI * i / n - Math.PI / 2;
      r = (i % 2 ? 34 : 47) + ((i * 7) % 5) - 2;
      pts += (50 + r * Math.cos(a)).toFixed(1) + ',' + (50 + r * Math.sin(a)).toFixed(1) + ' ';
    }
    if (lines) {
      for (i = 0; i < 6; i++) {
        a = Math.PI * 2 * i / 6 + 0.32;
        sp += '<path d="M' + (50 + 53 * Math.cos(a)).toFixed(1) + ' ' + (50 + 53 * Math.sin(a)).toFixed(1) + 'L' + (50 + 66 * Math.cos(a)).toFixed(1) + ' ' + (50 + 66 * Math.sin(a)).toFixed(1) + '" stroke="' + INK + '" stroke-width="3" stroke-linecap="round"/>';
      }
    }
    return '<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">' + sp +
      '<polygon points="' + pts.trim() + '" fill="' + fill + '" stroke="' + INK + '" stroke-width="2.5" stroke-linejoin="round"/>' +
      '<text x="50" y="52" text-anchor="middle" dominant-baseline="central" font-family="' + FONT + '" font-weight="900" letter-spacing=".5" font-size="' +
      (text.length > 2 ? 20 : 28) + '" fill="' + txt + '">' + text + '</text></svg>';
  }

  /* =====================================================================
     漫画小插图：steps 三格（怎么玩）· gen 四格（出题中）· empty 单格（空态）· stack 单格（档案）
     用法：<div class="comic" data-comic="gen"></div>
     ===================================================================== */
  function cpanel(x, y, w, h, r, fill) { return '<rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" rx="' + r + '" fill="' + (fill || '#fff') + '" stroke="' + INK + '" stroke-width="2.5"/>'; }
  function ctext(x, y, t, size, fill, rot, weight) {
    return '<text x="' + x + '" y="' + y + '" text-anchor="middle" font-family="' + FONT + '" font-size="' + size + '" font-weight="' + (weight || 800) + '" fill="' + fill + '"' +
      (rot ? ' transform="rotate(' + rot + ' ' + x + ' ' + y + ')"' : '') + '>' + t + '</text>';
  }
  function sfx(x, y, t, color, size, rot) {
    return '<text x="' + x + '" y="' + y + '" text-anchor="middle" font-family="' + FONT + '" font-size="' + (size || 13) + '" font-weight="900" letter-spacing="1" fill="' + color + '"' +
      ' stroke="' + INK + '" stroke-width="3" stroke-linejoin="round" paint-order="stroke" transform="rotate(' + (rot == null ? -8 : rot) + ' ' + x + ' ' + y + ')">' + t + '</text>';
  }
  function star4(x, y, r, fill) {
    return '<path d="M' + x + ' ' + (y - r) + 'q' + (r * .25) + ' ' + (r * .75) + ' ' + r + ' ' + r + 'q-' + (r * .75) + ' ' + (r * .25) + ' -' + r + ' ' + r +
      'q-' + (r * .25) + ' -' + (r * .75) + ' -' + r + ' -' + r + 'q' + (r * .75) + ' -' + (r * .25) + ' ' + r + ' -' + r + 'z" fill="' + (fill || YELLOW) + '" stroke="' + INK + '" stroke-width="1.6" stroke-linejoin="round"/>';
  }
  function cnum(x, y, n) { return '<circle cx="' + x + '" cy="' + y + '" r="8" fill="' + INK + '"/>' + ctext(x, y + 3.6, n, 10, '#fff', 0, 900); }
  function cap(x, y, w, t) { return '<path d="M' + (x + 2) + ' ' + y + 'h' + (w - 4) + 'v10a8 8 0 0 1-8 8h-' + (w - 16) + 'a8 8 0 0 1-8-8z" fill="' + YELLOW + '"/>' + ctext(x + w / 2, y + 15, t, 11.5, INK, 0, 900); }
  var CLINE = '#D9CFB8';
  function paper(x, y, w, h, rot, marks) {
    var g = '<g transform="translate(' + x + ' ' + y + ')' + (rot ? ' rotate(' + rot + ')' : '') + '"><rect width="' + w + '" height="' + h + '" rx="4" fill="#fff" stroke="' + INK + '" stroke-width="2"/>';
    for (var i = 1; i <= 3; i++) g += '<path d="M7 ' + (12 + i * 9) + 'h' + (w - 14 - (i % 2) * 8) + '" stroke="' + CLINE + '" stroke-width="2" stroke-linecap="round"/>';
    return g + (marks || '') + '</g>';
  }
  var check = function (x, y, s, c) { return '<path d="M' + x + ' ' + (y + s * .5) + 'l' + (s * .4) + ' ' + (s * .45) + 'l' + (s * .9) + ' -' + s + '" fill="none" stroke="' + (c || '#2EAD63') + '" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'; };

  var COMICS = {};
  /* 三格：写一句 → AI 出题 → 开始闯关 */
  COMICS.steps = function () {
    var out = '<svg viewBox="0 0 330 84" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">';
    [0, 120, 240].forEach(function (x, i) {
      out += '<g class="cp" data-p="' + (i + 1) + '">' + cpanel(x, 0, 96, 84, 14, '#fff') + '<g clip-path="url(#cp' + i + ')">';
      if (i === 0) {
        out += '<rect x="' + (x + 14) + '" y="12" width="68" height="42" rx="4" fill="#FFFDF4" stroke="' + INK + '" stroke-width="2"/>' +
          '<path d="M' + (x + 24) + ' 8v48" stroke="' + '#E8452F' + '" stroke-width="1.5" opacity=".45"/>' +
          [22, 32, 42].map(function (yy) { return '<path d="M' + (x + 30) + ' ' + yy + 'h46" stroke="' + CLINE + '" stroke-width="1.8" stroke-linecap="round"/>'; }).join('') +
          '<path d="M' + (x + 31) + ' 21q6-3 11 0t12 0" fill="none" stroke="' + INK + '" stroke-width="2" stroke-linecap="round"/>' +
          '<g transform="rotate(-38 ' + (x + 66) + ' 36)"><rect x="' + (x + 50) + '" y="32" width="30" height="9" rx="2" fill="' + YELLOW + '" stroke="' + INK + '" stroke-width="2"/>' +
          '<path d="M' + (x + 80) + ' 32l9 4.5-9 4.5z" fill="#F9CBA6" stroke="' + INK + '" stroke-width="2" stroke-linejoin="round"/><path d="M' + (x + 84) + ' 34.5l3 2-3 2z" fill="' + INK + '"/></g>';
      } else if (i === 1) {
        out += '<rect x="' + (x + 15) + '" y="10" width="66" height="44" rx="7" fill="#fff" stroke="' + INK + '" stroke-width="2"/>' +
          '<circle cx="' + (x + 28) + '" cy="21" r="8" fill="' + '#2F6BDE' + '" stroke="' + INK + '" stroke-width="2"/>' + ctext(x + 28, 25, 'Q', 10, '#fff', 0, 900) +
          '<path d="M' + (x + 41) + ' 19h30M' + (x + 41) + ' 27h22" stroke="' + INK + '" stroke-width="2.2" stroke-linecap="round" opacity=".75"/>' +
          ['A', 'B', 'C', 'D'].map(function (k, j) { return '<rect x="' + (x + 21 + j * 14) + '" y="37" width="12" height="12" rx="3" fill="' + [YELLOW, '#DCE7FF', '#D8F3E2', '#FFE3DC'][j] + '" stroke="' + INK + '" stroke-width="1.6"/>' + ctext(x + 27 + j * 14, 46.2, k, 7.5, INK, 0, 900); }).join('') +
          star4(x + 86, 13, 5) + star4(x + 11, 49, 4, '#fff');
      } else {
        out += eggAt(x + 44, 34, .27, 'cheer') +
          '<path d="M' + (x + 66) + ' 14v26" stroke="' + INK + '" stroke-width="2.2" stroke-linecap="round"/><path d="M' + (x + 66) + ' 14h16l-4 5 4 5h-16z" fill="' + '#E8452F' + '" stroke="' + INK + '" stroke-width="1.8" stroke-linejoin="round"/>' +
          star4(x + 86, 46, 4.5);
      }
      out += '</g>' + cap(x, 62, 96, ['① 写一句', '② AI 出题', '③ 开始闯关'][i]) + '</g>';
      if (i < 2) out += '<path d="M' + (x + 103) + ' 34l5 6-5 6" fill="none" stroke="' + INK + '" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" opacity=".55"/>';
    });
    return out + '<defs><clipPath id="cp0"><rect x="1" y="1" width="94" height="60" rx="13"/></clipPath><clipPath id="cp1"><rect x="121" y="1" width="94" height="60" rx="13"/></clipPath><clipPath id="cp2"><rect x="241" y="1" width="94" height="60" rx="13"/></clipPath></defs></svg>';
  };
  /* 四格：出题中的四个瞬间 */
  COMICS.gen = function () {
    var out = '<svg viewBox="0 0 224 224" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">';
    var pos = [[0, 0], [120, 0], [0, 120], [120, 120]];
    pos.forEach(function (p, i) {
      var x = p[0], y = p[1], cx = x + 52, cy = y + 54;
      out += '<g class="cp" data-p="' + (i + 1) + '">' + cpanel(x, y, 104, 104, 14, i === 2 ? '#FFFDF4' : '#fff') + '<g clip-path="url(#cg' + i + ')">';
      if (i === 0) {
        out += eggAt(cx, cy - 6, .3, 'think') +
          '<path d="M' + (x + 20) + ' ' + (y + 88) + 'q16-9 32 0q16-9 32 0v8q-16-7-32 0q-16-7-32 0z" fill="#fff" stroke="' + INK + '" stroke-width="2.2" stroke-linejoin="round"/>' +
          '<path d="M' + (x + 24) + ' ' + (y + 91) + 'h24M' + (x + 56) + ' ' + (y + 91) + 'h24" stroke="' + CLINE + '" stroke-width="1.6" stroke-linecap="round"/>' +
          '<g fill="#fff" stroke="' + INK + '" stroke-width="1.8"><circle cx="' + (x + 90) + '" cy="' + (y + 22) + '" r="4"/><circle cx="' + (x + 96) + '" cy="' + (y + 28) + '" r="3"/></g>' +
          sfx(x + 86, y + 99, '哗哗', '#2F6BDE', 10, -6);
      } else if (i === 1) {
        out += eggAt(cx, cy, .3, 'panic') +
          [[14, 20, -18], [82, 26, 14], [20, 76, 12], [80, 74, -10]].map(function (q) {
            return '<g transform="rotate(' + q[2] + ' ' + (x + q[0] + 6) + ' ' + (y + q[1] + 8) + ')"><rect x="' + (x + q[0]) + '" y="' + (y + q[1]) + '" width="13" height="17" rx="2" fill="#fff" stroke="' + INK + '" stroke-width="1.6"/><path d="M' + (x + q[0] + 3) + ' ' + (y + q[1] + 6) + 'h7M' + (x + q[0] + 3) + ' ' + (y + q[1] + 10) + 'h5" stroke="#B8B2A4" stroke-width="1.4" stroke-linecap="round"/></g>';
          }).join('') + sfx(cx, y + 20, '唰唰', '#E8452F', 12);
      } else if (i === 2) {
        out += '<g stroke="' + INK + '" stroke-width="2.2" stroke-linecap="round">' + [0, 45, 90, 135, 180, 225, 270, 315].map(function (a) {
          var r = a * Math.PI / 180; return '<path d="M' + (cx + 17 * Math.cos(r)).toFixed(1) + ' ' + (y + 30 + 17 * Math.sin(r)).toFixed(1) + 'L' + (cx + 23 * Math.cos(r)).toFixed(1) + ' ' + (y + 30 + 23 * Math.sin(r)).toFixed(1) + '"/>';
        }).join('') + '</g>' +
          '<circle cx="' + cx + '" cy="' + (y + 30) + '" r="11" fill="' + YELLOW + '" stroke="' + INK + '" stroke-width="2.2"/>' +
          '<rect x="' + (cx - 5) + '" y="' + (y + 40) + '" width="10" height="7" rx="2" fill="#fff" stroke="' + INK + '" stroke-width="2"/>' +
          eggAt(cx, y + 82, .22, 'happy') + sfx(x + 86, y + 18, '叮！', '#2EAD63', 13);
      } else {
        out += paper(x + 24, y + 14, 46, 56, -6, check(6, 22, 8) + check(6, 40, 8) + '<circle cx="35" cy="46" r="9" fill="none" stroke="#E8452F" stroke-width="2"/>' + ctext(35, 50, '优', 10, '#B8321F', 0, 900)) +
          eggAt(x + 80, y + 78, .22, 'cheer') + star4(x + 92, y + 24, 5) + star4(x + 14, y + 84, 4);
      }
      out += '</g>' + cnum(x + 13, y + 13, i + 1) + '</g>';
    });
    return out + '<defs>' + pos.map(function (p, i) { return '<clipPath id="cg' + i + '"><rect x="' + (p[0] + 1.2) + '" y="' + (p[1] + 1.2) + '" width="101.6" height="101.6" rx="13"/></clipPath>'; }).join('') + '</defs></svg>';
  };
  /* 单格：空态 */
  COMICS.empty = function () {
    return '<svg viewBox="0 0 224 120" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><g class="cp">' +
      cpanel(0, 0, 224, 120, 16, '#fff') + '<g clip-path="url(#ce)">' +
      paper(20, 26, 72, 84, -7, '<path d="M14 6v74" stroke="#E8452F" stroke-width="1.5" opacity=".4"/>') +
      '<path d="M114 62q8-13 19-5" fill="none" stroke="' + INK + '" stroke-width="2" stroke-linecap="round" stroke-dasharray="3 5"/>' +
      eggAt(174, 74, .4, 'shrug') + sfx(140, 27, '空空如也', '#2F6BDE', 15) + star4(206, 18, 4.5) +
      '</g></g><defs><clipPath id="ce"><rect x="1.2" y="1.2" width="221.6" height="117.6" rx="15"/></clipPath></defs></svg>';
  };
  /* 单格：学习档案越摞越厚 */
  COMICS.stack = function (labels) {
    labels = labels && labels.length ? labels.slice(0, 3) : ['TCP 三次握手', '学习动机', '光合作用'];
    var colors = ['#DCE7FF', '#D8F3E2', '#FFE3DC'], out = '<svg viewBox="0 0 343 108" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><g class="cp">' +
      cpanel(0, 0, 343, 108, 16, '#fff') + '<g clip-path="url(#cs)">';
    labels.forEach(function (t, i) {
      var y = 84 - i * 17, w = 104 - i * 6, x = 18 + i * 3;
      out += '<g><rect x="' + x + '" y="' + y + '" width="' + w + '" height="17" rx="4" fill="' + colors[i] + '" stroke="' + INK + '" stroke-width="2"/>' +
        '<rect x="' + x + '" y="' + y + '" width="7" height="17" rx="2" fill="' + INK + '" opacity=".85"/>' +
        '<text x="' + (x + 14) + '" y="' + (y + 12.2) + '" font-family="' + FONT + '" font-size="9.5" font-weight="800" fill="' + INK + '">' + t + '</text></g>';
    });
    /* 阿蛋坐在摞起的本子顶上：本子越少，坐得越低 */
    var top = 84 - (labels.length - 1) * 17;
    out += eggAt(66, top - 20, .2, 'cheer') + star4(136, 28, 5) + star4(128, 70, 4, '#fff') +
      '<path d="M152 22h176a10 10 0 0 1 10 10v34a10 10 0 0 1-10 10H170l-12 12v-12h-6a10 10 0 0 1-10-10V32a10 10 0 0 1 10-10z" fill="' + '#FFF4C7' + '" stroke="' + INK + '" stroke-width="2.2" stroke-linejoin="round"/>' +
      '<text x="166" y="45" font-family="' + FONT + '" font-size="14" font-weight="900" fill="' + INK + '">档案越来越厚啦</text>' +
      '<text x="166" y="63" font-family="' + FONT + '" font-size="10.5" font-weight="600" fill="#56514A">每闯一关，就多一本</text>' +
      '</g></g><defs><clipPath id="cs"><rect x="1.2" y="1.2" width="340.6" height="105.6" rx="15"/></clipPath></defs></svg>';
    return out;
  };
  var CUID = 0;
  /* u 为实例编号：让同一页里多幅漫画的 clipPath id 不重复 */
  function comic(name, arg, u) { return (COMICS[name] || COMICS.stack)(arg).replace(/(#|id=")(cp\d|cg\d|ce|cs)(?=[")])/g, '$1$2' + u); }

  /* =====================================================================
     手机外壳 / 填充 / 缩放
     ===================================================================== */
  var SYS = '<svg width="58" height="12" viewBox="0 0 58 12" fill="#23211D"><rect x="0" y="7" width="2.5" height="4" rx="1"/><rect x="4" y="5" width="2.5" height="6" rx="1"/><rect x="8" y="3" width="2.5" height="8" rx="1"/><rect x="12" y="1" width="2.5" height="10" rx="1"/><path d="M27 5.2a7 7 0 0 1 9 0l-1.6 1.9a4.5 4.5 0 0 0-5.8 0z"/><circle cx="31.5" cy="9.5" r="1.8"/><rect x="42" y="1.5" width="14" height="9" rx="2.5" fill="none" stroke="#23211D" stroke-width="1.5"/><rect x="44" y="3.5" width="8" height="5" rx="1"/><rect x="57" y="4" width="1.5" height="4" rx=".75"/></svg>';
  var CAP = '<div class="capsule"><span class="capsule__ic">' + icon('more') + '</span><span class="capsule__ic">' + icon('target') + '</span></div>';

  function mount(sc) {
    ['sysbar', 'navbar', 'capsule--float', 'tabbar', 'homebar'].forEach(function (c) {
      sc.querySelectorAll('.' + c).forEach(function (n) { n.remove(); });
    });
    var nav = sc.dataset.nav || 'home', title = sc.dataset.title || 'AI 知识闯关';
    var top = '<div class="sysbar"><span>9:41</span>' + SYS + '</div>';
    if (nav === 'home') top += '<div class="navbar"><div class="navbar__title">' + title + '</div>' + CAP + '</div>';
    else if (nav === 'sub') top += '<div class="navbar navbar--sub"><span class="navbar__back">' + icon('back') + '</span><div class="navbar__title">' + title + '</div>' + CAP + '</div>';
    else top += '<div class="capsule capsule--float"><span class="capsule__ic">' + icon('more') + '</span><span class="capsule__ic">' + icon('target') + '</span></div>';
    sc.insertAdjacentHTML('afterbegin', top);
    var tab = sc.dataset.tab || 'none';
    if (tab !== 'none') {
      sc.insertAdjacentHTML('beforeend', '<div class="tabbar"><a class="' + (tab === 'home' ? 'on' : '') + '">' + iconEl('flag') + '<span>闯关</span></a><a class="' + (tab === 'me' ? 'on' : '') + '">' + iconEl('user') + '<span>我的</span></a></div>');
    }
    sc.insertAdjacentHTML('beforeend', '<div class="homebar"></div>');
  }

  function paint(root) {
    root.querySelectorAll('.mascot[data-cast], .mascot[data-mood]').forEach(function (el) {
      var kind = el.dataset.cast || 'dan';
      el.innerHTML = (CAST[kind] || egg)(el.dataset.mood || 'idle');
    });
    root.querySelectorAll('.ic[data-icon]').forEach(function (el) { el.innerHTML = icon(el.dataset.icon); });
    root.querySelectorAll('.comic[data-comic]').forEach(function (el) {
      if (el.dataset.done) return;
      el.innerHTML = comic(el.dataset.comic, el.dataset.labels ? el.dataset.labels.split('|') : null, ++CUID);
      el.dataset.done = '1';
    });
    root.querySelectorAll('.burst').forEach(function (el) {
      if (el.dataset.done) return;
      var t = el.dataset.text || el.textContent.trim();
      el.innerHTML = burst(t, el.dataset.tone, el.hasAttribute('data-lines'));
      if (el.hasAttribute('data-pop')) el.classList.add('anim-pop');
      el.dataset.done = '1';
    });
  }

  function fit() {
    var ps = document.querySelectorAll('.phone');
    for (var i = 0; i < ps.length; i++) {
      var sc = ps[i].querySelector('.screen');
      if (!sc) continue;
      var w = parseInt(sc.dataset.w, 10) || 375;
      sc.style.setProperty('--s', (ps[i].clientWidth / w).toFixed(4));
    }
  }

  function init() {
    document.querySelectorAll('.screen:not([data-w])').forEach(mount);
    paint(document);
    fit();
    if ('ResizeObserver' in window) {
      var ro = new ResizeObserver(fit);
      document.querySelectorAll('.phone').forEach(function (p) { ro.observe(p); });
    } else {
      window.addEventListener('resize', fit);
    }
  }

  window.PROTO = { cast: CAST, icon: icon, iconEl: iconEl, burst: burst, comic: comic, mount: mount, paint: paint, fit: fit };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
