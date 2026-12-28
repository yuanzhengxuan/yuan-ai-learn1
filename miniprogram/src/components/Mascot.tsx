import { View } from '@tarojs/components'

import { buildMascotSvg, type MascotCast } from './mascotSvg'

interface MascotProps {
  cast?: MascotCast
  mood?: string
  size?: 'xs' | 's' | 'm' | 'l' | 'xl'
  className?: string
}

/** SVG 通过 data-URI 背景图渲染（小程序不支持内联 <svg> 标签） */
export default function Mascot({ cast = 'dan', mood = 'idle', size = 's', className = '' }: MascotProps) {
  const svg = buildMascotSvg(cast, mood)
  const uri = `url("data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}")`
  return <View className={`mascot mascot--${size} ${className}`} style={{ backgroundImage: uri }} />
}
