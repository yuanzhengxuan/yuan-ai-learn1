/**
 * 原创角色 SVG 生成（阿蛋 / 鸭梨 / 橡皮），严格按 comic v0.7 原型 proto.js 还原。
 * 小程序不支持内联 <svg> 标签，这里生成 SVG 字符串后用 data-URI 背景图渲染。
 */

const INK = '#23211D'
const BODY = '#FFFDF4'
const MOUTH = '#8B2F2F'
const DROP = '#A6D4FF'
const BAND = '#F9CBA6'
const BLUSH = '#FFB4A8'
const YELLOW = '#FFD43B'
const ORANGE = '#FF8A3D'
const PEAR = '#BFE08A'
const PINK = '#FF9DB0'
const FONT = 'MiSans, HarmonyOS Sans SC, PingFang SC, Microsoft YaHei, sans-serif'
const VIEW = '-6 -14 212 224'

function open(): string {
  return `<svg viewBox="${VIEW}" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">`
}

function S(d: string, w = 5.5): string {
  return `<path d="${d}" fill="none" stroke="${INK}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`
}

function DOT(x: number, y: number, r = 7): string {
  return (
    `<circle cx="${x}" cy="${y}" r="${r}" fill="${INK}"/>` +
    `<circle cx="${(x + r * 0.37).toFixed(1)}" cy="${(y - r * 0.37).toFixed(1)}" r="${(r * 0.33).toFixed(1)}" fill="#fff"/>`
  )
}

function HAND(x: number, y: number): string {
  return `<circle cx="${x}" cy="${y}" r="7" fill="${BODY}" stroke="${INK}" stroke-width="4"/>`
}

function ARM(d: string): string {
  return `<path d="${d}" fill="none" stroke="${INK}" stroke-width="6" stroke-linecap="round"/>`
}

function drop(x: number, y: number, s = 1): string {
  return (
    `<path d="M${x} ${y}q${11 * s} ${15 * s} 0 ${22 * s}q${-11 * s} ${-7 * s} 0 ${-22 * s}z" ` +
    `fill="${DROP}" stroke="${INK}" stroke-width="3.5" stroke-linejoin="round"/>`
  )
}

function blush(x1: number, x2: number, y: number): string {
  return (
    `<g fill="${BLUSH}" opacity=".85">` +
    `<ellipse cx="${x1}" cy="${y}" rx="10" ry="5.5"/><ellipse cx="${x2}" cy="${y}" rx="10" ry="5.5"/></g>`
  )
}

function spark(d1: string, d2: string): string {
  return `<g fill="${YELLOW}" stroke="${INK}" stroke-width="3" stroke-linejoin="round"><path d="${d1}"/><path d="${d2}"/></g>`
}

/* ================= 阿蛋 · 学伴 ================= */
const EGG = 'M100 14C138 14 170 64 170 120C170 162 140 186 100 186C60 186 30 162 30 120C30 64 62 14 100 14Z'
const A_IDLE = ARM('M31 132q-16 4-20 15') + HAND(10, 148) + ARM('M169 132q16 4 20 15') + HAND(190, 148)
const A_UP = ARM('M42 90q-18-10-22-26') + HAND(19, 62) + ARM('M158 90q18-10 22-26') + HAND(181, 62)
const A_SHRUG = ARM('M30 124q-18-2-25-13') + HAND(4, 110) + ARM('M170 124q18-2 25-13') + HAND(196, 110)
const A_THINK = ARM('M31 132q-16 4-20 15') + HAND(10, 148) + ARM('M169 140q4 14-14 22q-10 4-20 0') + HAND(134, 162)

const B_IDLE = S('M58 84q12-8 24-2M118 82q12-6 24 2', 5)
const B_UP = S('M56 74q12-11 25-5M119 69q13-6 25 5', 5)
const B_SAD = S('M58 92q12-13 24-7M118 85q12-6 24 7', 5)
const B_THINK = S('M58 84q12-8 24-2M115 74q14-5 27 4', 5)
const E_ARC = S('M62 106q10-15 20 0M118 106q10-15 20 0')
const E_X = S('M64 97l16 16M80 97l-16 16M120 97l16 16M136 97l-16 16')
const E_WINK = S('M62 106q10-15 20 0') + S('M118 105q10 9 20 0')
const E_PANIC =
  `<g fill="#fff" stroke="${INK}" stroke-width="4"><circle cx="72" cy="104" r="14"/><circle cx="128" cy="104" r="14"/></g>` +
  `<circle cx="76" cy="100" r="4.6" fill="${INK}"/><circle cx="124" cy="100" r="4.6" fill="${INK}"/>`
const M_SMILE = S('M84 136q16 14 32 0')
const M_FLAT = S('M86 140h28')
const M_WAVE = S('M78 144q8-9 15 0t15 0t15 0')
const M_SMIRK = S('M84 140q16 10 30-4')
const M_GRIN =
  `<path d="M74 130q26 40 52 0z" fill="${MOUTH}" stroke="${INK}" stroke-width="5.5" stroke-linejoin="round"/>` +
  '<path d="M88 151q12 10 24 0z" fill="#FF8F86"/>'
const M_O = `<ellipse cx="100" cy="144" rx="10" ry="13" fill="${MOUTH}" stroke="${INK}" stroke-width="5.5"/>`
const TEARS = drop(56, 112, 0.8) + drop(155, 112, 0.8)
const SWEAT = drop(172, 54)
const THOUGHT =
  `<path d="M140 26q-6-14 10-14q6-12 22-8q16-6 18 10q10 8-2 14q-8 8-20 3q-16 6-22-2z" fill="#fff" stroke="${INK}" stroke-width="3.5" stroke-linejoin="round"/>` +
  `<text x="165" y="23" text-anchor="middle" font-family="${FONT}" font-size="24" fill="${INK}">…</text>` +
  `<circle cx="137" cy="34" r="4.5" fill="#fff" stroke="${INK}" stroke-width="3"/>` +
  `<circle cx="130" cy="44" r="3" fill="#fff" stroke="${INK}" stroke-width="2.5"/>`
const SPARK_E = spark('M22 36l4 10 10 4-10 4-4 10-4-10-10-4 10-4z', 'M180 116l3 8 8 3-8 3-3 8-3-8-8-3 8-3z')
const LINES =
  `<g stroke="${INK}" stroke-width="4" stroke-linecap="round"><path d="M4 78l18 5M0 106l20 0M4 134l18-5M196 78l-18 5M200 106l-20 0M196 134l-18-5"/></g>`

interface DanMood {
  brow: string
  eye: string
  mouth: string
  arm: string
  behind?: string
  extra?: string
}

const DAN: Record<string, DanMood> = {
  idle: { brow: B_IDLE, eye: DOT(72, 104) + DOT(128, 104), mouth: M_SMILE, arm: A_IDLE },
  think: { brow: B_THINK, eye: DOT(76, 98) + DOT(132, 98), mouth: M_SMIRK, arm: A_THINK, behind: THOUGHT },
  happy: { brow: B_UP, eye: E_ARC, mouth: M_GRIN, arm: A_UP },
  ouch: { brow: B_SAD, eye: E_X, mouth: M_WAVE, arm: A_UP, extra: TEARS },
  cheer: { brow: B_UP, eye: E_WINK, mouth: M_GRIN, arm: A_UP, behind: SPARK_E },
  panic: { brow: B_UP, eye: E_PANIC, mouth: M_O, arm: A_UP, behind: LINES, extra: SWEAT },
  shrug: { brow: B_SAD, eye: DOT(72, 104) + DOT(128, 104), mouth: M_FLAT, arm: A_SHRUG }
}

function eggInner(mood: string): string {
  const f = DAN[mood] || DAN.idle
  return (
    '<ellipse cx="100" cy="198" rx="54" ry="5" fill="rgba(35,33,29,.14)"/>' +
    (f.behind || '') +
    `<path d="${EGG}" fill="${BODY}" stroke="${INK}" stroke-width="6" stroke-linejoin="round"/>` +
    S('M82 186q-3 10 6 10M118 186q3 10-6 10', 6) +
    f.arm +
    S('M120 20l5 9-7 6 6 9', 3.5) +
    `<g transform="rotate(-22 122 32)"><rect x="101" y="25" width="42" height="14" rx="7" fill="${BAND}" stroke="${INK}" stroke-width="3.5"/>` +
    `<g fill="${INK}" opacity=".3"><circle cx="113" cy="32" r="1.4"/><circle cx="122" cy="32" r="1.4"/><circle cx="131" cy="32" r="1.4"/></g></g>` +
    blush(54, 146, 127) +
    f.brow +
    f.eye +
    f.mouth +
    (f.extra || '')
  )
}

function egg(mood: string): string {
  return open() + eggInner(mood) + '</svg>'
}

/* ================= 鸭梨 · 压力与提醒 ================= */
const D_WING: Record<string, string> = {
  idle: ARM('M40 134q-16 6-18 20') + HAND(22, 156) + ARM('M160 134q16 6 18 20') + HAND(178, 156),
  press: ARM('M48 104q-22-8-26-26') + HAND(20, 76) + ARM('M152 104q22-8 26-26') + HAND(180, 76),
  relief: ARM('M48 106q-22-10-26-28') + HAND(20, 76) + ARM('M152 106q22-10 26-28') + HAND(180, 76),
  shrug: ARM('M40 128q-20-4-28-16') + HAND(10, 112) + ARM('M160 128q20-4 28-16') + HAND(190, 112)
}
const D_BROW: Record<string, string> = {
  idle: S('M70 54q9-6 18-1M112 53q9-5 18 1', 5),
  press: S('M70 60q9-11 18-6M112 54q9-5 18 6', 5),
  relief: S('M68 50q10-9 20-4M112 46q10-5 20 4', 5),
  shrug: S('M70 58q9-5 18-2M112 56q9-3 18 2', 5)
}
const D_EYE: Record<string, string> = {
  idle: DOT(80, 68, 6) + DOT(120, 68, 6),
  press:
    `<g fill="#fff" stroke="${INK}" stroke-width="3.5"><circle cx="80" cy="68" r="11"/><circle cx="120" cy="68" r="11"/></g>` +
    `<circle cx="82" cy="65" r="3.8" fill="${INK}"/><circle cx="118" cy="65" r="3.8" fill="${INK}"/>`,
  relief: S('M70 70q10-13 20 0M110 70q10-13 20 0'),
  shrug: DOT(80, 68, 6) + DOT(120, 68, 6)
}
const D_BEAK: Record<string, string> = {
  idle:
    `<ellipse cx="100" cy="88" rx="17" ry="8.5" fill="${ORANGE}" stroke="${INK}" stroke-width="4"/>` +
    S('M84 88h32', 2.5),
  press:
    `<ellipse cx="100" cy="91" rx="16" ry="12" fill="${ORANGE}" stroke="${INK}" stroke-width="4"/>` +
    `<ellipse cx="100" cy="95" rx="8" ry="4" fill="${MOUTH}"/>`,
  relief: `<path d="M82 84q18 16 36 0q-8 15-18 15t-18-15z" fill="${ORANGE}" stroke="${INK}" stroke-width="4" stroke-linejoin="round"/>`,
  shrug: `<ellipse cx="100" cy="88" rx="14" ry="6" fill="${ORANGE}" stroke="${INK}" stroke-width="4"/>`
}
const D_EXTRA: Record<string, string> = {
  idle: '',
  relief: spark('M64 -2l3 8 8 3-8 3-3 8-3-8-8-3 8-3z', 'M140 6l2.5 7 7 2.5-7 2.5-2.5 7-2.5-7-7-2.5 7-2.5z'),
  press: drop(160, 44) + drop(34, 52, 0.7) + S('M80 54q20 8 40 0', 3),
  shrug: ''
}

function duck(mood: string): string {
  const m = D_BEAK[mood] ? mood : 'idle'
  const pearT = m === 'relief' ? ' transform="translate(0 -16)"' : m === 'press' ? ' transform="rotate(10 100 30)"' : ''
  return (
    open() +
    '<ellipse cx="100" cy="199" rx="56" ry="5" fill="rgba(35,33,29,.14)"/>' +
    `<path d="M80 182l-7 12h15zM120 182l7 12h-15z" fill="${ORANGE}" stroke="${INK}" stroke-width="4" stroke-linejoin="round"/>` +
    `<ellipse cx="100" cy="128" rx="62" ry="54" fill="${YELLOW}" stroke="${INK}" stroke-width="6"/>` +
    `<circle cx="100" cy="74" r="40" fill="${YELLOW}" stroke="${INK}" stroke-width="6"/>` +
    D_WING[m] +
    `<g${pearT}><path d="M100 8c-9 0-13 9-9 16c-13 5-12 25 9 25s22-20 9-25c4-7 0-16-9-16z" fill="${PEAR}" stroke="${INK}" stroke-width="4.5" stroke-linejoin="round"/>` +
    S('M100 8q2-6 8-6', 3.5) +
    '</g>' +
    blush(66, 134, 82) +
    D_BROW[m] +
    D_EYE[m] +
    D_BEAK[m] +
    D_EXTRA[m] +
    '</svg>'
  )
}

/* ================= 橡皮 · 纠错 ================= */
const E_ARM: Record<string, string> = {
  idle: ARM('M40 124q-16 6-18 18') + HAND(21, 143) + ARM('M160 124q16 6 18 18') + HAND(179, 143),
  fix: ARM('M42 132q-20 8-18 28') + HAND(23, 161) + ARM('M158 132q20 8 18 28') + HAND(177, 161),
  symp: ARM('M40 124q-16 6-18 18') + HAND(21, 143) + ARM('M160 124q16 6 18 18') + HAND(179, 143),
  cheer: ARM('M46 98q-20-10-24-28') + HAND(21, 68) + ARM('M154 98q20-10 24-28') + HAND(179, 68)
}
const E_BROW: Record<string, string> = {
  idle: S('M68 63q9-6 18-1M114 62q9-5 18 1', 5),
  fix: S('M66 61q10 1 20 9M114 70q10-8 20-9', 5),
  symp: S('M66 67q9-11 20-6M114 61q11-5 20 6', 5),
  cheer: S('M66 59q10-10 20-4M114 55q10-6 20 4', 5)
}
const E_EYE: Record<string, string> = {
  idle: DOT(78, 77, 6) + DOT(122, 77, 6),
  fix: DOT(78, 78, 6.5) + DOT(122, 78, 6.5),
  symp: DOT(78, 78, 6) + DOT(122, 78, 6),
  cheer: S('M68 79q10-13 20 0M112 79q10-13 20 0')
}
const E_MOUTH: Record<string, string> = {
  idle: S('M88 84q12 8 24 0'),
  fix: `<ellipse cx="100" cy="87" rx="6.5" ry="4.5" fill="${MOUTH}" stroke="${INK}" stroke-width="4"/>`,
  symp: S('M84 88q8-7 16 0t16 0'),
  cheer: `<path d="M86 82q14 17 28 0z" fill="${MOUTH}" stroke="${INK}" stroke-width="4.5" stroke-linejoin="round"/>`
}
const CRUMB_BASE = `<g fill="${PINK}" stroke="${INK}" stroke-width="2"><circle cx="26" cy="182" r="3"/><circle cx="36" cy="188" r="2.2"/><circle cx="176" cy="184" r="2.6"/></g>`
const CRUMB: Record<string, string> = {
  idle: CRUMB_BASE,
  fix:
    CRUMB_BASE +
    `<g fill="${PINK}" stroke="${INK}" stroke-width="2"><circle cx="12" cy="150" r="3"/><circle cx="188" cy="148" r="2.6"/><circle cx="24" cy="66" r="2.2"/><circle cx="178" cy="62" r="2.4"/></g>`,
  symp: CRUMB_BASE,
  cheer: CRUMB_BASE
}
const E_EXTRA: Record<string, string> = {
  idle: '',
  symp: drop(160, 46) + drop(62, 84, 0.55),
  fix: S('M16 92q-10 14 0 28M184 92q10 14 0 28', 3.5),
  cheer: spark('M18 30l3 8 8 3-8 3-3 8-3-8-8-3 8-3z', 'M184 100l2.5 7 7 2.5-7 2.5-2.5 7-2.5-7-7-2.5 7-2.5z')
}

function eraser(mood: string): string {
  const m = E_MOUTH[mood] ? mood : 'idle'
  return (
    open() +
    '<ellipse cx="100" cy="199" rx="62" ry="5" fill="rgba(35,33,29,.14)"/>' +
    CRUMB[m] +
    S('M84 170q-3 10 6 10M116 170q3 10-6 10', 6) +
    `<rect x="42" y="58" width="116" height="112" rx="20" fill="${PINK}" stroke="${INK}" stroke-width="6"/>` +
    `<path d="M42 150q7 0 7 7q7 0 7 7q0 6-14 6z" fill="#fff" stroke="${INK}" stroke-width="3" stroke-linejoin="round"/>` +
    `<path d="M62 58h76q20 0 20 20v46H42V78q0-20 20-20z" fill="#fff" stroke="${INK}" stroke-width="6" stroke-linejoin="round"/>` +
    E_ARM[m] +
    S('M42 98h116', 3) +
    blush(64, 136, 70) +
    E_BROW[m] +
    E_EYE[m] +
    E_MOUTH[m] +
    E_EXTRA[m] +
    '</svg>'
  )
}

export type MascotCast = 'dan' | 'li' | 'pi'

export function buildMascotSvg(cast: MascotCast, mood: string): string {
  if (cast === 'li') return duck(mood)
  if (cast === 'pi') return eraser(mood)
  return egg(mood)
}
