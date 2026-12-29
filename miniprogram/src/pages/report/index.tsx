import { Button, Text, View } from '@tarojs/components'
import Taro, { useLoad, useRouter } from '@tarojs/taro'
import { useState } from 'react'

import Mascot from '../../components/Mascot'
import { ApiError, createShare, getReport } from '../../services/api'
import type { ReportData } from '../../types/api'
import { getSessionId } from '../../utils/storage'
import './index.scss'

type ViewMode = 'report' | 'review'

function scoreTitle(pct: number): string {
  if (pct >= 80) return '漂亮！'
  if (pct >= 60) return '还不错！'
  return '别灰心！'
}

export default function ReportPage() {
  const router = useRouter()
  const [view, setView] = useState<ViewMode>('report')
  const [report, setReport] = useState<ReportData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [shareOpen, setShareOpen] = useState(false)
  const [shareId, setShareId] = useState('')

  useLoad(() => {
    const sid = router.params.sessionId || getSessionId()
    if (!sid) {
      Taro.switchTab({ url: '/pages/index/index' })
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
        Taro.switchTab({ url: '/pages/index/index' })
        return
      }
      setError((e as Error).message || '报告生成失败，请重试')
    } finally {
      setLoading(false)
    }
  }

  const again = () => {
    Taro.switchTab({ url: '/pages/index/index' })
  }

  const openShare = async () => {
    if (!report) return
    setShareOpen(true)
    if (!shareId) {
      try {
        const data = await createShare(report.sessionId)
        setShareId(data.shareId)
      } catch {
        setShareId('')
      }
    }
  }

  const m1Toast = () => {
    Taro.showToast({ title: '保存长图 · 后续版本', icon: 'none' })
  }

  const shareTitle = report
    ? `我在「AI 知识闯关」拿下 ${report.scorePct}%！主题：${report.topic}`
    : 'AI 知识闯关'

  Taro.useShareAppMessage(() => {
    if (report && shareId) {
      return {
        title: shareTitle,
        path: `/pages/share/index?shareId=${shareId}`
      }
    }
    return { title: shareTitle, path: '/pages/index/index' }
  })

  const m1ToastOld = () => {
    Taro.showToast({ title: 'M1 功能，敬请期待', icon: 'none' })
  }
  void m1ToastOld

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

  if (error || !report) {
    return (
      <View className="report-page">
        <View className="report-body report-center">
          <Text className="h1">报告没出来</Text>
          <Text className="small muted">{error || '请稍后再试'}</Text>
          <Button className="btn btn--primary btn--block" onClick={() => report && load(report.sessionId)}>
            重试
          </Button>
          <Button className="btn btn--ghost btn--block" onClick={again}>
            回到首页
          </Button>
        </View>
      </View>
    )
  }

  if (view === 'review') {
    return (
      <View className="report-page">
        <View className="report-body report-body--pad">
          <View className="hd hd--flat rowline">
            <Text className="small b">
              {report.topic} · {report.difficulty === 'easy' ? '基础' : report.difficulty === 'hard' ? '进阶' : '中等'} · {report.total} 题
            </Text>
            <View className="flow">
              <Text className="tag tag--ok">{report.correctCount} 对</Text>
              <Text className="tag tag--no">{report.total - report.correctCount} 错</Text>
            </View>
          </View>
          <View className="stack">
            {report.details.map((d) => (
              <View key={d.questionId} className={`hd hd--flat hd--tight strip${d.correct ? '' : ' strip--bad'}`}>
                <Text className={`strip__n ${d.correct ? 'strip__n--ok' : 'strip__n--no'}`}>{d.index + 1}</Text>
                <View className="grow">
                  <Text className="small b">{d.stem}</Text>
                  <View className="tiny" style={{ marginTop: '4px' }}>
                    <Text className="pen b">我的答案 {d.selectedKey}</Text>
                    <Text> · </Text>
                    <Text style={{ color: 'var(--green-d)', fontWeight: 800 }}>
                      正确 {d.correctKey} {d.options.find((o) => o.key === d.correctKey)?.text || ''}
                    </Text>
                    <Text> · {Math.round(d.elapsedMs / 1000)}s</Text>
                  </View>
                  <Text className="tiny muted strip__exp">{d.explanation}</Text>
                  <View className="tag tag--no strip__kp">{d.knowledgePoint}</View>
                </View>
              </View>
            ))}
          </View>
          <View className="report-foot">
            <Button className="btn btn--primary btn--block" onClick={() => setView('report')}>
              返回报告
            </Button>
          </View>
        </View>
      </View>
    )
  }

  const weakNames = report.weakPoints.map((w) => w.knowledgePoint).join('、')

  return (
    <View className="report-page">
      <View className="report-body report-body--pad">
        <View className="hd hd--tape report-hd">
          <View className="stamp report-stamp">{report.scorePct >= 60 ? '通关' : '再练'}</View>
          <View className="score">
            <Text className="score__num">
              {report.scorePct}
              <Text className="score__pct">%</Text>
            </Text>
            <View className="grow">
              <View className="h2">
                这一关，<Text className="hl-y">{scoreTitle(report.scorePct)}</Text>
              </View>
              <Text className="small muted">
                {report.topic} · {report.difficulty === 'easy' ? '基础' : report.difficulty === 'hard' ? '进阶' : '中等'} · {report.total} 题
              </Text>
              <View className="kpi">
                <View className="kpi__cell">
                  <Text className="kpi__b">{report.correctCount}/{report.total}</Text>
                  <Text className="kpi__s">答对</Text>
                </View>
                <View className="kpi__cell">
                  <Text className="kpi__b">
                    {String(Math.floor(report.durationMs / 60000)).padStart(2, '0')}:
                    {String(Math.floor((report.durationMs % 60000) / 1000)).padStart(2, '0')}
                  </Text>
                  <Text className="kpi__s">用时</Text>
                </View>
                <View className="kpi__cell">
                  <Text className="kpi__b">{report.total}</Text>
                  <Text className="kpi__s">题数</Text>
                </View>
              </View>
            </View>
          </View>
        </View>

        <View className="hd">
          <View className="rowline">
            <Text className="h3">💡 知识总结</Text>
            <Text className={report.summarySource === 'ai' ? 'tag tag--ai' : 'tag tag--warn'}>
              {report.summarySource === 'ai' ? `AI 总结 · ${report.summary.length} 条` : '规则生成'}
            </Text>
          </View>
          <View className="pts">
            {report.summary.map((s, i) => (
              <View key={i} className="pts__li">
                <Text className="pts__n">{i + 1}</Text>
                <Text className="pts__t">{s}</Text>
              </View>
            ))}
          </View>
        </View>

        <View className="hd">
          <Text className="h3">薄弱知识点</Text>
          {report.weakPoints.length > 0 ? (
            <View className="flow" style={{ marginTop: '8px' }}>
              {report.weakPoints.map((w) => (
                <Text key={w.knowledgePoint} className="tag tag--no">
                  {w.knowledgePoint} · 错 {w.wrongCount}
                </Text>
              ))}
            </View>
          ) : (
            <Text className="small muted" style={{ marginTop: '6px' }}>
              全对，没有薄弱点
            </Text>
          )}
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
            <Button className="btn btn--sm btn--m1" onClick={openShare}>
              分享报告
            </Button>
            <Button
              className="btn btn--sm btn--m1"
              onClick={() => Taro.navigateTo({ url: '/pages/analysis/index' })}
            >
              学习分析
            </Button>
          </View>
          {weakNames ? null : null}
        </View>
      </View>

      {shareOpen && (
        <View className="share-layer">
          <View className="share-mask" onClick={() => setShareOpen(false)} />
          <View className="sheet share-sheet">
            <View className="sheet__grab" />
            <View className="h2 center">把成绩单甩给好友</View>
            <View className="card-mini">
              <Text className="small muted">微信聊天里的卡片样式</Text>
              <View className="t">{shareTitle}</View>
              <View className="cover">
                {report.scorePct}% · {report.scorePct >= 60 ? '通关' : '再练'}
              </View>
              <Text className="s">好友点开可看报告摘要，还能直接开一套同主题的题</Text>
            </View>
            <Button
              className="btn btn--primary btn--block"
              openType="share"
              onClick={() => {
                if (Taro.getEnv() === Taro.ENV_TYPE.WEB) {
                  Taro.showToast({ title: '请在微信小程序内转发', icon: 'none' })
                } else {
                  setShareOpen(false)
                }
              }}
            >
              发给微信好友
            </Button>
            <View className="grid2">
              <Button className="btn btn--sm" onClick={m1Toast}>
                保存长图
              </Button>
              <Button className="btn btn--sm" onClick={() => setShareOpen(false)}>
                取消
              </Button>
            </View>
          </View>
        </View>
      )}
    </View>
  )
}
