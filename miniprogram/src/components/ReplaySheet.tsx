import { Button, Text, View } from '@tarojs/components'
import Taro from '@tarojs/taro'
import { useState } from 'react'

import Mascot from './Mascot'
import type { Difficulty, ReportData } from '../types/api'
import { setDraftConfig } from '../utils/storage'
import './ReplaySheet.scss'

interface ReplaySheetProps {
  report: ReportData
  onClose: () => void
}

const LABELS: Record<Difficulty, string> = { easy: '基础', medium: '中等', hard: '进阶' }
const NEXT: Record<Difficulty, Difficulty | null> = { easy: 'medium', medium: 'hard', hard: null }

export default function ReplaySheet({ report, onClose }: ReplaySheetProps) {
  const next = NEXT[report.difficulty]
  const recommendUpgrade = report.scorePct >= 80 && next !== null
  const [difficulty, setDifficulty] = useState<Difficulty>(
    recommendUpgrade && next ? next : report.difficulty
  )
  const count: 5 | 10 = report.requestedCount === 10 ? 10 : 5
  const hint = recommendUpgrade && next
    ? `这次拿到 ${report.scorePct}%，下一套建议挑战「${LABELS[next]}」。`
    : next
      ? `这次是「${LABELS[report.difficulty]}」${report.scorePct}%，选个难度再练一套。`
      : '已经是最高难度「进阶」，继续巩固吧。'

  const go = () => {
    setDraftConfig({
      topic: report.topic,
      difficulty,
      count,
      source: report.source,
      knowledgePoints: report.source === 'weak_points' ? report.knowledgePoints : undefined
    })
    onClose()
    Taro.redirectTo({ url: '/pages/generating/index' }).catch(() => {
      Taro.showToast({ title: '打开生成页失败，请重试', icon: 'none' })
    })
  }

  return (
    <View className="replay-layer">
      <View className="replay-mask" onClick={onClose} />
      <View className="replay-sheet">
        <View className="sheet__grab" />
        <View className="replay-hero">
          <Mascot cast="li" mood={recommendUpgrade ? 'relief' : 'press'} size="xs" />
          <View className="grow">
            <View className="h2">再练一套</View>
            <Text className="small muted">
              {report.topic} · {LABELS[report.difficulty]} · {report.total} 题 · {report.scorePct}%
            </Text>
          </View>
        </View>

        <View className="note note--flat small">{hint}</View>
        {report.source === 'weak_points' && report.knowledgePoints.length > 0 ? (
          <Text className="tiny muted">再练知识点：{report.knowledgePoints.join('、')}</Text>
        ) : null}

        <View className="replay-row">
          <Text className="replay-row__label">难度</Text>
          <View className="seg">
            {(['easy', 'medium', 'hard'] as Difficulty[]).map((value) => (
              <Text
                key={value}
                className={`chip chip--${value === 'easy' ? 'easy' : value === 'medium' ? 'mid' : 'hard'}${
                  difficulty === value ? ' chip--on' : ''
                }`}
                onClick={() => setDifficulty(value)}
              >
                {LABELS[value]}
              </Text>
            ))}
          </View>
        </View>

        <View className="grid2">
          <Button className="btn btn--sm" onClick={onClose}>
            取消
          </Button>
          <Button className="btn btn--sm btn--primary" onClick={go}>
            生成 {count} 道新题
          </Button>
        </View>
      </View>
    </View>
  )
}
