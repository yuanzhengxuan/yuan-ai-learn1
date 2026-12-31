import { Button, Text, View } from '@tarojs/components'
import Taro, { useLoad, useRouter } from '@tarojs/taro'
import { useState } from 'react'

import Mascot from '../../components/Mascot'
import { ApiError, getShare, login } from '../../services/api'
import type { ShareData } from '../../types/api'
import { getToken, setDraftConfig } from '../../utils/storage'
import { formatDay, mmss } from '../../utils/format'
import './index.scss'

export default function ShareLanding() {
  const router = useRouter()
  const shareId = router.params.shareId || ''
  const [data, setData] = useState<ShareData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [starting, setStarting] = useState(false)

  const load = async () => {
    if (!shareId) {
      setError('分享链接不完整')
      setLoading(false)
      return
    }
    setLoading(true)
    setError('')
    try {
      setData(await getShare(shareId))
    } catch (e) {
      setError((e as Error).message || '分享不存在或已失效')
    } finally {
      setLoading(false)
    }
  }

  useLoad(() => {
    load()
  })

  const start = async () => {
    if (!data || starting) return
    setStarting(true)
    try {
      if (!getToken()) {
        await login()
      }
      setDraftConfig({
        topic: data.topic,
        difficulty: data.difficulty,
        count: (data.total === 10 ? 10 : 5) as 5 | 10
      })
      Taro.navigateTo({ url: '/pages/generating/index' })
    } catch (e) {
      if (e instanceof ApiError && e.code === 'QUOTA_EXCEEDED') {
        Taro.showToast({ title: e.message, icon: 'none' })
      } else {
        Taro.showToast({ title: (e as Error).message || '登录开小差了，请重试', icon: 'none' })
      }
    } finally {
      setStarting(false)
    }
  }

  if (loading) {
    return (
      <View className="share-page">
        <View className="share-body share-center">
          <Text className="h1">加载中…</Text>
        </View>
      </View>
    )
  }

  if (error || !data) {
    return (
      <View className="share-page">
        <View className="share-body share-center">
          <Mascot cast="dan" mood="shrug" size="l" />
          <Text className="h1" style={{ marginTop: '10px' }}>
            分享不存在或已失效
          </Text>
          <Button
            className="btn btn--primary btn--block"
            onClick={() => Taro.switchTab({ url: '/pages/index/index' })}
          >
            去闯我自己的一关
          </Button>
        </View>
      </View>
    )
  }

  const diffLabel = data.difficulty === 'easy' ? '基础' : data.difficulty === 'hard' ? '进阶' : '中等'

  return (
    <View className="share-page">
      <View className="share-body">
        <View className="hd hd--yellow share-hero">
          <Text className="small b">好友「{data.nickname}」的闯关成绩单</Text>
          <View className="score share-score">
            <Text className="score__num">
              {data.scorePct}
              <Text className="score__pct">%</Text>
            </Text>
          </View>
          <Text className="b">
            {data.topic} · {diffLabel} · {data.total} 题
          </Text>
          <Text className="small" style={{ opacity: 0.8 }}>
            用时 {mmss(data.durationMs)} · {formatDay(data.finishedAt)}
          </Text>
        </View>

        <View className="hd">
          <View className="rowline">
            <Text className="h3">报告摘要</Text>
            <Text className={data.summarySource === 'ai' ? 'tag tag--ai' : 'tag tag--warn'}>
              {data.summarySource === 'ai' ? 'AI 总结' : '规则生成'}
            </Text>
          </View>
          <View className="pts">
            {data.summary.map((s, i) => (
              <View key={i} className="pts__li">
                <Text className="pts__n">{i + 1}</Text>
                <Text className="pts__t">{s}</Text>
              </View>
            ))}
          </View>
        </View>

        <View className="note note--flat small muted">免登录可看摘要；完整逐题回看仅本人可见。</View>

        <View className="share-foot">
          <Button className="btn btn--primary btn--block" loading={starting} onClick={start}>
            我也要闯这一关
          </Button>
          <Text className="center small muted">同一主题，AI 重新出 {data.total} 道新题</Text>
        </View>
      </View>
    </View>
  )
}

// 引用避免未使用告警（开始闯关时写 sessionId 由生成中页负责）
void getToken === undefined
