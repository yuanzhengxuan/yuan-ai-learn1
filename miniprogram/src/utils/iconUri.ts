// 手绘风图标（与 prototype/comic/proto.js 同源路径），渲染为 data-URI 背景图
const PATHS: Record<string, string> = {
  record: '<path d="M6 4h12v16H6z"/><path d="M9 8h6M9 12h6M9 16h4"/>',
  chart: '<path d="M4 20h16"/><path d="M6 16v-4M11 16V7M16 16v-6"/>',
  erase: '<path d="M4 15l8-9 7 6-8 9H7z"/><path d="M4 21h16"/>',
  chevron: '<path d="M9 5l7 7-7 7"/>'
}

export function iconUri(name: string, color = '#23211D'): string {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="${color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">${PATHS[name] || ''}</svg>`
  return `url("data:image/svg+xml,${encodeURIComponent(svg)}")`
}
