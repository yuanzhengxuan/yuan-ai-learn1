/** 漫画小插图：stack 单格（学习档案越摞越厚）· empty 单格（空态）
 *  与 prototype/comic/proto.js 的 COMICS.stack / COMICS.empty 同源复刻，
 *  吉祥物复用 components/mascotSvg 的 SVG（嵌套 <svg> 定位）。 */

import { buildMascotSvg } from '../components/mascotSvg'

const INK = '#23211D'
const YELLOW = '#FFD43B'
const CLINE = '#D9CFB8'
const FONT = 'MiSans, HarmonyOS Sans SC, PingFang SC, Microsoft YaHei, sans-serif'

function esc(s: string): string {
  return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')
}

function cpanel(x: number, y: number, w: number, h: number, r: number, fill = '#fff'): string {
  return `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}" stroke="${INK}" stroke-width="2.5"/>`
}

function sfx(x: number, y: number, t: string, color: string, size = 13, rot = -8): string {
  return (
    `<text x="${x}" y="${y}" text-anchor="middle" font-family="${FONT}" font-size="${size}" font-weight="900" letter-spacing="1" fill="${color}"` +
    ` stroke="${INK}" stroke-width="3" stroke-linejoin="round" paint-order="stroke" transform="rotate(${rot} ${x} ${y})">${esc(t)}</text>`
  )
}

function star4(x: number, y: number, r: number, fill = YELLOW): string {
  return (
    `<path d="M${x} ${y - r}q${r * 0.25} ${r * 0.75} ${r} ${r}q-${r * 0.75} ${r * 0.25} -${r} ${r}` +
    `q-${r * 0.25} -${r * 0.75} -${r} -${r}q${r * 0.75} -${r * 0.25} ${r} -${r}z" fill="${fill}" stroke="${INK}" stroke-width="1.6" stroke-linejoin="round"/>`
  )
}

function paper(x: number, y: number, w: number, h: number, rot: number, marks = ''): string {
  let g =
    `<g transform="translate(${x} ${y})${rot ? ` rotate(${rot})` : ''}">` +
    `<rect width="${w}" height="${h}" rx="4" fill="#fff" stroke="${INK}" stroke-width="2"/>`
  for (let i = 1; i <= 3; i++) {
    g += `<path d="M7 ${12 + i * 9}h${w - 14 - (i % 2) * 8}" stroke="${CLINE}" stroke-width="2" stroke-linecap="round"/>`
  }
  return g + marks + '</g>'
}

/** 嵌套吉祥物：mascot viewBox 为 "-6 -14 212 224"，把艺术中心 (100,96) 缩放后对齐到 (cx,cy) */
function eggAt(cx: number, cy: number, s: number, cast: 'dan' | 'li' | 'pi', mood: string): string {
  const inner = buildMascotSvg(cast, mood)
  const withPos = inner.replace(
    /<svg viewBox="([^"]+)"([^>]*)>/,
    `<svg x="${(cx - 106 * s).toFixed(1)}" y="${(cy - 110 * s).toFixed(1)}" width="${(212 * s).toFixed(1)}" height="${(224 * s).toFixed(1)}" viewBox="$1"$2>`
  )
  return withPos
}

/** M1-04「我的」底部：学习档案越摞越厚（labels 取最近主题，最多 3 个） */
export function buildStackComicSvg(labels: string[]): string {
  const ls = labels.length ? labels.slice(0, 3) : ['TCP 三次握手', '学习动机', '光合作用']
  const colors = ['#DCE7FF', '#D8F3E2', '#FFE3DC']
  let out =
    `<svg viewBox="0 0 343 108" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><g>` +
    cpanel(0, 0, 343, 108, 16, '#fff') +
    `<g clip-path="url(#mcs)">`
  ls.forEach((t, i) => {
    const y = 84 - i * 17
    const w = 104 - i * 6
    const x = 18 + i * 3
    out +=
      `<g><rect x="${x}" y="${y}" width="${w}" height="17" rx="4" fill="${colors[i]}" stroke="${INK}" stroke-width="2"/>` +
      `<rect x="${x}" y="${y}" width="7" height="17" rx="2" fill="${INK}" opacity=".85"/>` +
      `<text x="${x + 14}" y="${y + 12.2}" font-family="${FONT}" font-size="9.5" font-weight="800" fill="${INK}">${esc(t)}</text></g>`
  })
  const top = 84 - (ls.length - 1) * 17
  out +=
    eggAt(66, top - 20, 0.2, 'dan', 'cheer') +
    star4(136, 28, 5) +
    star4(128, 70, 4, '#fff') +
    `<path d="M152 22h176a10 10 0 0 1 10 10v34a10 10 0 0 1-10 10H170l-12 12v-12h-6a10 10 0 0 1-10-10V32a10 10 0 0 1 10-10z" fill="#FFF4C7" stroke="${INK}" stroke-width="2.2" stroke-linejoin="round"/>` +
    `<text x="166" y="45" font-family="${FONT}" font-size="14" font-weight="900" fill="${INK}">档案越来越厚啦</text>` +
    `<text x="166" y="63" font-family="${FONT}" font-size="10.5" font-weight="600" fill="#56514A">每闯一关，就多一本</text>` +
    `</g><defs><clipPath id="mcs"><rect x="1.2" y="1.2" width="340.6" height="105.6" rx="15"/></clipPath></defs></svg>`
  return out
}

/** 空态单格（M1-04 无记录时 / 空态引导） */
export function buildEmptyComicSvg(): string {
  return (
    `<svg viewBox="0 0 224 120" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><g>` +
    cpanel(0, 0, 224, 120, 16, '#fff') +
    `<g clip-path="url(#mce)">` +
    paper(20, 26, 72, 84, -7, '<path d="M14 6v74" stroke="#E8452F" stroke-width="1.5" opacity=".4"/>') +
    `<path d="M114 62q8-13 19-5" fill="none" stroke="${INK}" stroke-width="2" stroke-linecap="round" stroke-dasharray="3 5"/>` +
    eggAt(174, 74, 0.4, 'dan', 'shrug') +
    sfx(140, 27, '空空如也', '#2F6BDE', 15) +
    star4(206, 18, 4.5) +
    `</g></g><defs><clipPath id="mce"><rect x="1.2" y="1.2" width="221.6" height="117.6" rx="15"/></clipPath></defs></svg>`
  )
}

export function svgToDataUri(svg: string): string {
  return `url("data:image/svg+xml,${encodeURIComponent(svg)}")`
}
