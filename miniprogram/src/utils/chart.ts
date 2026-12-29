/** 学习分析折线图：按原型 chartSvg() 生成（viewBox 0 0 300 128，网格 + 折线 + 圆点 + 末点黄圈标注） */

export interface ChartSvgOptions {
  values: number[]
  /** 末点标注文字（如 "80%"），默认取最后一位的数值+% */
  lastLabel?: string
}

function esc(s: string): string {
  return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
}

export function buildTrendChartSvg({ values, lastLabel }: ChartSvgOptions): string {
  const n = values.length
  const x0 = 36
  const x1 = 290
  const xs = (n === 1 ? [163] : values.map((_, i) => x0 + ((x1 - x0) * i) / (n - 1))).map((x) => x.toFixed(1))
  const ys = values.map((v) => (110 - v * 0.9).toFixed(1))
  const line = xs.map((x, i) => `${i ? 'L' : 'M'}${x} ${ys[i]}`).join('')
  const dots = xs
    .map((x, i) => `<circle cx="${x}" cy="${ys[i]}" r="4.5" fill="#fff" stroke="#23211D" stroke-width="2.5"/>`)
    .join('')
  const lastX = Number(xs[n - 1])
  const lastY = Number(ys[n - 1])
  const labelY = Math.max(14, lastY - 14)
  const label = esc(lastLabel ?? `${values[n - 1]}%`)
  return (
    `<svg viewBox="0 0 300 128" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="正确率趋势折线图">` +
    `<g stroke="#E2D8C0" stroke-width="1.5"><path d="M30 20H292M30 65H292M30 110H292"/></g>` +
    `<g font-size="10" fill="#8A8376" text-anchor="end" font-family="Segoe UI, PingFang SC, Microsoft YaHei, sans-serif">` +
    `<text x="26" y="24">100</text><text x="26" y="69">50</text><text x="26" y="114">0</text></g>` +
    `<path d="${line}" fill="none" stroke="#2F6BDE" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>` +
    dots +
    `<circle cx="${lastX}" cy="${lastY}" r="7" fill="#FFD43B" stroke="#23211D" stroke-width="3"/>` +
    `<text x="${lastX - 4}" y="${labelY}" text-anchor="middle" font-size="13" font-weight="800" fill="#B8321F" font-family="Segoe UI, PingFang SC, Microsoft YaHei, sans-serif">${label}</text>` +
    `</svg>`
  )
}

export function svgToDataUri(svg: string): string {
  return `url("data:image/svg+xml,${encodeURIComponent(svg)}")`
}
