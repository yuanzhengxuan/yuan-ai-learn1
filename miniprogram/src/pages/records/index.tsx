import { Button, Text, View } from '@tarojs/components'
import Taro, { useDidShow, useReachBottom } from '@tarojs/taro'
import { useState } from 'react'

import Mascot from '../../components/Mascot'
import { listSessions } from '../../services/api'
import type { RecordItem } from '../../types/api'
import { formatFinishedAt, mmss } from '../../utils/format'
import './index.scss'

export default function Records() {
  const [items, setItems] = useState<RecordItem[]>([])
  const [nextCursor, setNextCursor] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [loadingMore, setLoadingMore] = useState(false)
  const [error, setError] = useState('')

  const loadFirst = async () => {
    setLoading(true)
    setError('')
    try {
      const data = await listSessions(20)
      setItems(data.items)
      setNextCursor(data.nextCursor)
    } catch (e) {
      setError((e as Error).message || '加载失败，请重试')
    } finally {
      setLoading(false)
    }
  }

  useDidShow(() => {
    loadFirst()
  })

  // 原型 M1-05：上滑加载更早的记录
  useReachBottom(() => {
    if (nextCursor && !loadingMore) {
      loadMore()
    }
  })

  const loadMore = async () => {
    if (!nextCursor || loadingMore) return
    setLoadingMore(true)
    try {
      const data = await listSessions(20, nextCursor)
      setItems((prev) => [...prev, ...data.items])
      setNextCursor(data.nextCursor)
    } catch (e) {
      Taro.showToast({ title: (e as Error).message || '加载失败', icon: 'none' })
    } finally {
      setLoadingMore(false)
    }
  }

  if (loading) {
    return (
      <View className="rec-page">
        <View className="rec-body rec-center">
          <Text className="h1">加载中…</Text>
        </View>
      </View>
    )
  }

  if (error) {
    return (
      <View className="rec-page">
        <View className="rec-body rec-center">
          <Text className="h1">加载失败</Text>
          <Text className="small muted">{error}</Text>
          <Button className="btn btn--primary btn--block" onClick={loadFirst}>
            重试
          </Button>
        </View>
      </View>
    )
  }

  if (items.length === 0) {
    return (
      <View className="rec-page">
        <View className="rec-body rec-center">
          <Mascot cast="dan" mood="shrug" size="xl" />
          <View className="h1" style={{ marginTop: '10px' }}>
            还<Text className="hl-y">一张</Text>卷子都没有
          </View>
          <Text className="small muted">闯第一关，成绩单就会出现在这里</Text>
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

  return (
    <View className="rec-page">
      <View className="rec-body">
        <View className="rowline">
          <Text className="b">{items.length} 次闯关</Text>
          <Text className="small muted">按时间倒序</Text>
        </View>
        <View className="stack stack--6">
          {items.map((it) => {
            const wrong = it.total - it.correctCount
            return (
              <View
                key={it.sessionId}
                className="row rec-row"
                onClick={() => Taro.navigateTo({ url: `/pages/report/index?sessionId=${it.sessionId}` })}
              >
                <View className="row__main">
                  <View className="row__t">{it.topic}</View>
                  <View className="row__s">
                    {formatFinishedAt(it.finishedAt)} · {it.difficulty === 'easy' ? '基础' : it.difficulty === 'hard' ? '进阶' : '中等'} ·{' '}
                    {it.total} 题 · {mmss(it.durationMs)}
                  </View>
                </View>
                {wrong > 0 ? (
                  <Text className="tag tag--no">错 {wrong}</Text>
                ) : (
                  <Text className="tag tag--ok">全对</Text>
                )}
                <Text className={`row__r${it.scorePct >= 60 ? '' : ' no'}`}>{it.scorePct}%</Text>
              </View>
            )
          })}
        </View>
        {nextCursor ? (
          <Text className="small muted center">
            {loadingMore ? '加载中…' : '上滑加载更早的记录'}
          </Text>
        ) : (
          <Text className="small muted center">没有更早的记录啦 · 点任意一条看完整报告</Text>
        )}
      </View>
    </View>
  )
}
