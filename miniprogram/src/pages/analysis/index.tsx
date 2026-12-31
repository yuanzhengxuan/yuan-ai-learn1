import { Button, ScrollView, Text, View } from '@tarojs/components'
import Taro, { useDidShow } from '@tarojs/taro'
import { useState } from 'react'

import Mascot from '../../components/Mascot'
import { getStats } from '../../services/api'
import type { StatsData } from '../../types/api'
import { buildTrendChartSvg, svgToDataUri } from '../../utils/chart'
import RetrainSheet from '../../components/RetrainSheet'
import './index.scss'

export default function Analysis() {
  const [data, setData] = useState<StatsData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [sheetOpen, setSheetOpen] = useState(false)
  const [retrainDefaults, setRetrainDefaults] = useState<string[]>([])
  const [selectedKp, setSelectedKp] = useState<string | null>(null)

  const load = async () => {
    setLoading(true)
    setError('')
    try {
      const next = await getStats()
      setData(next)
      setSelectedKp((prev) =>
        prev && next.knowledgeTrends.some((item) => item.knowledgePoint === prev) ? prev : null
      )
    } catch (e) {
      setError((e as Error).message || '加载失败，请重试')
    } finally {
      setLoading(false)
    }
  }

  useDidShow(() => {
    load()
  })

  if (loading) {
    return (
      <View className="ana-page">
        <View className="ana-body ana-center">
          <Text className="h1">加载中…</Text>
        </View>
      </View>
    )
  }

  if (error) {
    return (
      <View className="ana-page">
        <View className="ana-body ana-center">
          <Text className="h1">加载失败</Text>
          <Text className="small muted">{error}</Text>
          <Button className="btn btn--primary btn--block" onClick={load}>
            重试
          </Button>
        </View>
      </View>
    )
  }

  const d = data as StatsData
  const hasAny = d.stats.totalSessions > 0
  const hasWeak = d.weakPoints.length > 0

  if (!hasAny) {
    return (
      <View className="ana-page">
        <View className="ana-body ana-center">
          <Mascot cast="dan" mood="shrug" size="xl" />
          <View className="h1" style={{ marginTop: '10px' }}>
            还没有<Text className="hl-y">可以分析</Text>的数据
          </View>
          <Text className="small muted">闯一关之后，这里会有趋势和薄弱点</Text>
          <Button
            className="btn btn--primary rec-empty-btn"
            onClick={() => Taro.switchTab({ url: '/pages/index/index' })}
          >
            去闯第一关
          </Button>
        </View>
      </View>
    )
  }

  const maxWrong = hasWeak ? d.weakPoints[0].wrongCount : 1
  const knowledgeTrends = d.knowledgeTrends || []
  const activeKp =
    selectedKp && knowledgeTrends.some((item) => item.knowledgePoint === selectedKp) ? selectedKp : null
  const currentTrend = activeKp
    ? knowledgeTrends.find((item) => item.knowledgePoint === activeKp)?.points || []
    : d.trend
  const chartValues = currentTrend.map((point) => point.scorePct)
  const chartSvg = chartValues.length ? buildTrendChartSvg({ values: chartValues }) : ''

  const openRetrain = (defaults: string[]) => {
    setRetrainDefaults(defaults)
    setSheetOpen(true)
  }

  return (
    <View className="ana-page">
      <View className="ana-body">
        <View className="kpi">
          <View className="kpi__cell">
            <Text className="kpi__b">{d.stats.totalSessions}</Text>
            <Text className="kpi__s">累计闯关</Text>
          </View>
          <View className="kpi__cell">
            <Text className="kpi__b">{d.stats.totalAnswers}</Text>
            <Text className="kpi__s">累计答题</Text>
          </View>
          <View className="kpi__cell">
            <Text className="kpi__b">{d.stats.correctRate}%</Text>
            <Text className="kpi__s">总正确率</Text>
          </View>
        </View>

        <View className="hd">
          <View className="rowline">
            <Text className="h3">正确率趋势</Text>
            <Text className="small muted">
              {activeKp ? `该知识点最近 ${currentTrend.length} 次` : `最近 ${currentTrend.length} 次`}
            </Text>
          </View>
          <ScrollView scrollX className="ana-kp-scroll">
            <View className="ana-kp-row">
              <Text
                className={`chip${activeKp === null ? ' chip--on' : ''}`}
                onClick={() => setSelectedKp(null)}
              >
                总览
              </Text>
              {knowledgeTrends.map((item) => (
                <Text
                  key={item.knowledgePoint}
                  className={`chip${activeKp === item.knowledgePoint ? ' chip--on' : ''}`}
                  onClick={() => setSelectedKp(item.knowledgePoint)}
                >
                  {item.knowledgePoint}
                </Text>
              ))}
            </View>
          </ScrollView>
          {knowledgeTrends.length > 5 ? (
            <Text className="tiny muted ana-kp-hint">左右滑动选择更多知识点</Text>
          ) : null}
          {chartValues.length ? (
            <View className="chart" style={{ backgroundImage: svgToDataUri(chartSvg) }} />
          ) : (
            <View className="chart-empty small muted">该知识点还没有可统计的已报告练习</View>
          )}
        </View>

        <View className="hd">
          <View className="rowline">
            <Text className="h3">薄弱知识点 TOP5</Text>
            <Text className="small muted">按错题数</Text>
          </View>
          {hasWeak ? (
            <View className="stack stack--6" style={{ marginTop: '8px' }}>
              {d.weakPoints.map((w) => (
                <View key={w.knowledgePoint} className="bar">
                  <Text className="bar__lbl">{w.knowledgePoint}</Text>
                  <View className="bar__tr">
                    <View className="bar__f" style={{ width: `${Math.round((w.wrongCount / maxWrong) * 100)}%` }} />
                  </View>
                  <Text className="bar__n">{w.wrongCount}</Text>
                  <Text className="bar__retrain" onClick={() => openRetrain([w.knowledgePoint])}>
                    再练
                  </Text>
                </View>
              ))}
            </View>
          ) : (
            <Text className="small" style={{ marginTop: '6px' }}>
              目前没有错题，继续保持！
            </Text>
          )}
        </View>

        <View className="hero" style={{ marginTop: 'auto' }}>
          <Mascot cast="li" mood={hasWeak ? 'press' : 'cheer'} size="xs" />
          <View className={`bubble${hasWeak ? ' bubble--yellow' : ''}`}>
            {hasWeak ? '这几个点错得最多，要不要现在再练一轮？' : '目前没有错题，继续保持！'}
          </View>
        </View>

        <Button
          className={`btn btn--primary btn--block${hasWeak ? '' : ' btn--disabled'}`}
          disabled={!hasWeak}
          onClick={() => openRetrain(hasWeak ? d.weakPoints.slice(0, 2).map((w) => w.knowledgePoint) : [])}
        >
          针对薄弱点再练一套
        </Button>
      </View>

      {sheetOpen && (
        <RetrainSheet
          weakPoints={d.weakPoints}
          defaultSelected={retrainDefaults}
          onClose={() => setSheetOpen(false)}
        />
      )}
    </View>
  )
}
