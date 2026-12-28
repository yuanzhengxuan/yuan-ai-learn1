import { Button, Text, View } from '@tarojs/components'
import Taro, { useLoad } from '@tarojs/taro'
import { useState } from 'react'

import Mascot from '../../components/Mascot'
import { ApiError, getReport } from '../../services/api'
import type { ReportData } from '../../types/api'
import { getSessionId } from '../../utils/storage'
import './index.scss'

const DIFF_LABELS: Record<string, string> = { easy: '基础', medium: '中等', hard: '进阶' }

function fmtTime(ms: number): string {
  const s = Math.max(0, Math.floor(ms / 1000))
  const mm = String(Math.floor(s / 60)).padStart(2, '0')
  const ss = String(s % 60).padStart(2, '0')
  return `${mm}:${ss}`
}

function scoreTitle(pct: number): string {
  if (pct >= 80) return '漂亮！'
  if (pct >= 60) return '还不错！'
  return '别灰心！'
}

export default function Report() {
  const [report, setReport] = useState<ReportData | null>(null)
  const [view, setView] = useState<'report' | 'review'>('report')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useLoad(() => {
    const sid = getSessionId()
    if (!sid) {
      Taro.redirectTo({ url: '/pages/index/index' })
      return
    }
    load(sid)
  })

  const load = async (sid: string) => {
    setLoading(true)
    setError('')
    try {
      const data = await getReport(sid)
      setReport(data)
    } catch (e) {
      if (e instanceof ApiError && e.code === 'INCOMPLETE') {
        Taro.redirectTo({ url: '/pages/quiz/index' })
        return
      }
      if (e instanceof ApiError && (e.code === 'NOT_FOUND' || e.code === 'FORBIDDEN')) {
        Taro.redirectTo({ url: '/pages/index/index' })
        return
      }
      setError((e as Error).message || '报告生成失败，请重试')
    } finally {
      setLoading(false)
    }
  }

  const again = () => {
    Taro.redirectTo({ url: '/pages/index/index' })
  }

  const m1Toast = () => {
    Taro.showToast({ title: 'M1 功能，敬请期待', icon: 'none' })
  }

  if (loading) {
    return (
      <View className="report-page">
        <View className="report-body report-center">
          <Text className="h1">报告生成中…</Text>
          <Text className="small muted">正在整理本次闯关结果</Text>
        </View>
      </View>
    )
  }

  if (!report) {
    return (
      <View className="report-page">
        <View className="report-body report-center">
          <Mascot cast="dan" mood="panic" size="l" />
          <Text className="h2">报告没生成出来</Text>
          <Text className="small muted">{error || '请稍后再试'}</Text>
          <View className="report-foot">
            <Button className="btn btn--primary btn--block" onClick={() => load(getSessionId())}>
              重试
            </Button>
            <Button className="btn btn--ghost btn--block" onClick={again}>
              回到首页
            </Button>
          </View>
        </View>
      </View>
    )
  }

  const diffLabel = DIFF_LABELS[report.difficulty] || '中等'
  const total = report.total
  const wrongCount = total - report.correctCount

  if (view === 'review') {
    return (
      <View className="report-page">
        <View className="report-body">
          <View className="hd hd--flat rowline">
            <Text className="small b">
              {report.topic} · {diffLabel} · {total} 题
            </Text>
            <View className="flow">
              <Text className="tag tag--ok">{report.correctCount} 对</Text>
              <Text className="tag tag--no">{wrongCount} 错</Text>
            </View>
          </View>
          <View className="stack">
            {report.details.map((d) => (
              <View key={d.questionId} className={`hd hd--flat hd--tight strip${d.correct ? '' : ' strip--bad'}`}>
                <Text className={`strip__n ${d.correct ? 'strip__n--ok' : 'strip__n--no'}`}>{d.index + 1}</Text>
                <View className="grow">
                  <View className="small b">{d.stem}</View>
                  <View className="tiny muted strip__meta">
                    我的答案 {d.selectedKey} · 正确 {d.correctKey} · {fmtTime(d.elapsedMs)}
                  </View>
                  {!d.correct && <View className="small strip__exp">{d.explanation}</View>}
                  {!d.correct && <Text className="tag tag--no strip__kp">知识点 · {d.knowledgePoint}</Text>}
                </View>
              </View>
            ))}
          </View>
          <View className="report-foot">
            <Button className="btn btn--block" onClick={() => setView('report')}>
              返回报告
            </Button>
          </View>
        </View>
      </View>
    )
  }

  return (
    <View className="report-page">
      <View className="report-body">
        <View className="hd hd--tape">
          <Text className="stamp report-stamp">通关</Text>
          <View className="score">
            <View className="score__num">
              {report.scorePct}
              <Text className="score__pct">%</Text>
            </View>
            <View className="grow">
              <View className="h2">
                这一关，<Text className="hl-y">{scoreTitle(report.scorePct)}</Text>
              </View>
              <View className="small muted">
                {report.topic} · {diffLabel} · {total} 题
              </View>
              <View className="kpi">
                <View className="kpi__cell">
                  <Text className="kpi__b">
                    {report.correctCount}/{total}
                  </Text>
                  <Text className="kpi__s">答对</Text>
                </View>
                <View className="kpi__cell">
                  <Text className="kpi__b">{fmtTime(report.durationMs)}</Text>
                  <Text className="kpi__s">用时</Text>
                </View>
                <View className="kpi__cell">
                  <Text className="kpi__b">{total}</Text>
                  <Text className="kpi__s">题数</Text>
                </View>
              </View>
            </View>
          </View>
        </View>

        <View className="hd hd--tight">
          <View className="rowline">
            <Text className="h3">💡 知识总结</Text>
            {report.summarySource === 'ai' ? (
              <Text className="tag tag--ai">AI 总结 · {report.summary.length} 条</Text>
            ) : (
              <Text className="tag tag--warn">规则生成</Text>
            )}
          </View>
          <View className="pts">
            {report.summary.map((s, i) => (
              <View className="pts__li" key={i}>
                <Text className="pts__n">{i + 1}</Text>
                <Text className="pts__t">{s}</Text>
              </View>
            ))}
          </View>
        </View>

        <View className="hd hd--flat hd--tight">
          <Text className="h3">薄弱知识点</Text>
          <View className="flow weak-flow">
            {report.weakPoints.length > 0 ? (
              report.weakPoints.map((w) => (
                <Text key={w.knowledgePoint} className="tag tag--no">
                  {w.knowledgePoint} · 错 {w.wrongCount} 题
                </Text>
              ))
            ) : (
              <Text className="small muted">全对，没有薄弱点</Text>
            )}
            <Text className="small muted">由错题自动聚合，最多 5 个</Text>
          </View>
        </View>

        {report.summarySource === 'fallback' && (
          <View className="hero report-fallback">
            <Mascot cast="dan" mood="shrug" size="s" />
            <View className="bubble hero__bubble">
              AI 总结这次没写出来，先用规则版顶上——分数和薄弱点都是准的。
            </View>
          </View>
        )}

        <View className="report-foot">
          <View className="grid2">
            <Button className="btn btn--primary" onClick={again}>
              再练一套
            </Button>
            <Button className="btn" onClick={() => setView('review')}>
              逐题回看
            </Button>
          </View>
          <View className="grid2">
            <Button className="btn btn--sm btn--m1" onClick={m1Toast}>
              分享报告 · M1
            </Button>
            <Button className="btn btn--sm btn--m1" onClick={m1Toast}>
              学习分析 · M1
            </Button>
          </View>
        </View>
      </View>
    </View>
  )
}
