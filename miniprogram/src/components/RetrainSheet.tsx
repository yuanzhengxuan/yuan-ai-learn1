import { Button, ScrollView, Text, View } from '@tarojs/components'
import Taro from '@tarojs/taro'
import { useState } from 'react'

import Mascot from './Mascot'
import type { Difficulty, WeakPoint } from '../types/api'
import { setDraftConfig } from '../utils/storage'
import './RetrainSheet.scss'

interface RetrainSheetProps {
  weakPoints: WeakPoint[]
  defaultSelected: string[]
  onClose: () => void
}

const MAX_SELECTED = 3

export default function RetrainSheet({ weakPoints, defaultSelected, onClose }: RetrainSheetProps) {
  const [selected, setSelected] = useState<string[]>(defaultSelected.slice(0, MAX_SELECTED))
  const [difficulty, setDifficulty] = useState<Difficulty>('medium')
  const [count, setCount] = useState<5 | 10>(5)

  const toggle = (kp: string) => {
    setSelected((prev) => {
      if (prev.includes(kp)) return prev.filter((x) => x !== kp)
      if (prev.length >= MAX_SELECTED) {
        Taro.showToast({ title: `最多选 ${MAX_SELECTED} 个知识点`, icon: 'none' })
        return prev
      }
      return [...prev, kp]
    })
  }

  const go = () => {
    if (selected.length === 0) return
    setDraftConfig({
      topic: `薄弱点再练：${selected.join('、')}`,
      difficulty,
      count,
      source: 'weak_points',
      knowledgePoints: selected
    })
    onClose()
    Taro.navigateTo({ url: '/pages/generating/index' })
  }

  const kpChips = (
    <View className="flow">
      {weakPoints.map((w) => (
        <Text
          key={w.knowledgePoint}
          className={`chip${selected.includes(w.knowledgePoint) ? ' chip--on' : ''}`}
          onClick={() => toggle(w.knowledgePoint)}
        >
          {w.knowledgePoint}
        </Text>
      ))}
    </View>
  )

  return (
    <View className="retrain-layer">
      <View className="retrain-mask" onClick={onClose} />
      <View className="sheet retrain-sheet">
        <View className="sheet__grab" />
        <View className="hero">
          <Mascot cast="li" mood="press" size="xs" />
          <View className="grow">
            <View className="h2">再练一套薄弱点</View>
            <Text className="small muted">选 1–3 个知识点，AI 换个问法重新出题</Text>
          </View>
        </View>
        {weakPoints.length > 6 ? (
          <ScrollView scrollY className="retrain-kps retrain-kps--scroll">
            {kpChips}
          </ScrollView>
        ) : (
          kpChips
        )}
        <View className="fieldrow">
          <Text className="lbl">难度</Text>
          <View className="seg">
            <Text className={`chip chip--easy${difficulty === 'easy' ? ' chip--on' : ''}`} onClick={() => setDifficulty('easy')}>
              基础
            </Text>
            <Text className={`chip chip--mid${difficulty === 'medium' ? ' chip--on' : ''}`} onClick={() => setDifficulty('medium')}>
              中等
            </Text>
            <Text className={`chip chip--hard${difficulty === 'hard' ? ' chip--on' : ''}`} onClick={() => setDifficulty('hard')}>
              进阶
            </Text>
          </View>
        </View>
        <View className="fieldrow">
          <Text className="lbl">题量</Text>
          <View className="seg">
            <Text className={`chip${count === 5 ? ' chip--on' : ''}`} onClick={() => setCount(5)}>
              5 题
            </Text>
            <Text className={`chip${count === 10 ? ' chip--on' : ''}`} onClick={() => setCount(10)}>
              10 题
            </Text>
          </View>
        </View>
        <Button
          className={`btn btn--primary btn--block${selected.length ? '' : ' btn--disabled'}`}
          disabled={selected.length === 0}
          onClick={go}
        >
          生成 {count} 道新题
        </Button>
      </View>
    </View>
  )
}
