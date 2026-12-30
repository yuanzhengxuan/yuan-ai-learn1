import { View } from '@tarojs/components'

const INK = '#23211D'
const YELLOW = '#FFD43B'
const CLINE = '#D9CFB8'
const FONT = 'MiSans, HarmonyOS Sans SC, PingFang SC, Microsoft YaHei, sans-serif'

function ctext(x: number, y: number, t: string, size: number, fill: string, weight = 800): string {
  return `<text x="${x}" y="${y}" text-anchor="middle" font-family="${FONT}" font-size="${size}" font-weight="${weight}" fill="${fill}">${t}</text>`
}

function star4(x: number, y: number, r: number, fill = YELLOW): string {
  return (
    `<path d="M${x} ${y - r}q${r * 0.25} ${r * 0.75} ${r} ${r}q-${r * 0.75} ${r * 0.25} -${r} ${r}` +
    `q-${r * 0.25} -${r * 0.75} -${r} -${r}q${r * 0.75} -${r * 0.25} ${r} -${r}z" fill="${fill}" stroke="${INK}" stroke-width="1.6" stroke-linejoin="round"/>`
  )
}

function cap(x: number, y: number, w: number, t: string): string {
  return (
    `<path d="M${x + 2} ${y}h${w - 4}v10a8 8 0 0 1-8 8h-${w - 16}a8 8 0 0 1-8-8z" fill="${YELLOW}"/>` +
    ctext(x + w / 2, y + 15, t, 11.5, INK, 900)
  )
}

function buildStepsSvg(): string {
  // 第 3 格面板右边界到 336（含描边 337.25），viewBox 宽 338 才能完整显示右边框
  let out = '<svg viewBox="0 0 338 84" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
  const caps = ['① 写一句', '② AI 出题', '③ 开始闯关']
  ;[0, 120, 240].forEach((x, i) => {
    out += `<g><rect x="${x}" y="0" width="96" height="84" rx="14" fill="#fff" stroke="${INK}" stroke-width="2.5"/><g clip-path="url(#cp${i})">`
    if (i === 0) {
      out +=
        `<rect x="${x + 14}" y="12" width="68" height="42" rx="4" fill="#FFFDF4" stroke="${INK}" stroke-width="2"/>` +
        `<path d="M${x + 24} 8v48" stroke="#E8452F" stroke-width="1.5" opacity=".45"/>` +
        [22, 32, 42]
          .map((yy) => `<path d="M${x + 30} ${yy}h46" stroke="${CLINE}" stroke-width="1.8" stroke-linecap="round"/>`)
          .join('') +
        `<path d="M${x + 31} 21q6-3 11 0t12 0" fill="none" stroke="${INK}" stroke-width="2" stroke-linecap="round"/>` +
        `<g transform="rotate(-38 ${x + 66} 36)"><rect x="${x + 50}" y="32" width="30" height="9" rx="2" fill="${YELLOW}" stroke="${INK}" stroke-width="2"/>` +
        `<path d="M${x + 80} 32l9 4.5-9 4.5z" fill="#F9CBA6" stroke="${INK}" stroke-width="2" stroke-linejoin="round"/>` +
        `<path d="M${x + 84} 34.5l3 2-3 2z" fill="${INK}"/></g>`
    } else if (i === 1) {
      out +=
        `<rect x="${x + 15}" y="10" width="66" height="44" rx="7" fill="#fff" stroke="${INK}" stroke-width="2"/>` +
        `<circle cx="${x + 28}" cy="21" r="8" fill="#2F6BDE" stroke="${INK}" stroke-width="2"/>` +
        ctext(x + 28, 25, 'Q', 10, '#fff', 900) +
        `<path d="M${x + 41} 19h30M${x + 41} 27h22" stroke="${INK}" stroke-width="2.2" stroke-linecap="round" opacity=".75"/>` +
        ['A', 'B', 'C', 'D']
          .map(
            (k, j) =>
              `<rect x="${x + 21 + j * 14}" y="37" width="12" height="12" rx="3" fill="${[YELLOW, '#DCE7FF', '#D8F3E2', '#FFE3DC'][j]}" stroke="${INK}" stroke-width="1.6"/>` +
              ctext(x + 27 + j * 14, 46.2, k, 7.5, INK, 900)
          )
          .join('') +
        star4(x + 86, 13, 5) +
        star4(x + 11, 49, 4, '#fff')
    } else {
      out +=
        `<g transform="translate(${x + 44 - 100 * 0.27} ${34 - 105 * 0.27}) scale(0.27)">` +
        eggCheerInner() +
        '</g>' +
        `<path d="M${x + 66} 14v26" stroke="${INK}" stroke-width="2.2" stroke-linecap="round"/>` +
        `<path d="M${x + 66} 14h16l-4 5 4 5h-16z" fill="#E8452F" stroke="${INK}" stroke-width="1.8" stroke-linejoin="round"/>` +
        star4(x + 86, 46, 4.5)
    }
    out += `</g>${cap(x, 62, 96, caps[i])}</g>`
    if (i < 2) {
      out += `<path d="M${x + 103} 34l5 6-5 6" fill="none" stroke="${INK}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" opacity=".55"/>`
    }
  })
  return (
    out +
    `<defs><clipPath id="cp0"><rect x="1" y="1" width="94" height="60" rx="13"/></clipPath>` +
    `<clipPath id="cp1"><rect x="121" y="1" width="94" height="60" rx="13"/></clipPath>` +
    `<clipPath id="cp2"><rect x="241" y="1" width="94" height="60" rx="13"/></clipPath></defs></svg>`
  )
}

/** 阿蛋 cheer 简化版（与 mascot.ts 同源，避免循环依赖） */
function eggCheerInner(): string {
  const INK2 = '#23211D'
  const BODY = '#FFFDF4'
  const EGG = 'M100 14C138 14 170 64 170 120C170 162 140 186 100 186C60 186 30 162 30 120C30 64 62 14 100 14Z'
  const arm =
    '<path d="M42 90q-18-10-22-26" fill="none" stroke="' + INK2 + '" stroke-width="6" stroke-linecap="round"/>' +
    '<circle cx="19" cy="62" r="7" fill="' + BODY + '" stroke="' + INK2 + '" stroke-width="4"/>' +
    '<path d="M158 90q18-10 22-26" fill="none" stroke="' + INK2 + '" stroke-width="6" stroke-linecap="round"/>' +
    '<circle cx="181" cy="62" r="7" fill="' + BODY + '" stroke="' + INK2 + '" stroke-width="4"/>'
  const face =
    '<path d="M56 74q12-11 25-5M119 69q13-6 25 5" fill="none" stroke="' + INK2 + '" stroke-width="5" stroke-linecap="round"/>' +
    '<path d="M62 106q10-15 20 0" fill="none" stroke="' + INK2 + '" stroke-width="5.5" stroke-linecap="round"/>' +
    '<path d="M118 105q10 9 20 0" fill="none" stroke="' + INK2 + '" stroke-width="5.5" stroke-linecap="round"/>' +
    '<path d="M74 130q26 40 52 0z" fill="#8B2F2F" stroke="' + INK2 + '" stroke-width="5.5" stroke-linejoin="round"/>'
  return (
    '<ellipse cx="100" cy="198" rx="54" ry="5" fill="rgba(35,33,29,.14)"/>' +
    `<path d="${EGG}" fill="${BODY}" stroke="${INK2}" stroke-width="6" stroke-linejoin="round"/>` +
    arm +
    face
  )
}

export default function ComicSteps() {
  const svg = buildStepsSvg()
  const uri = `url("data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}")`
  return <View className="comic comic--steps" style={{ backgroundImage: uri }} />
}
