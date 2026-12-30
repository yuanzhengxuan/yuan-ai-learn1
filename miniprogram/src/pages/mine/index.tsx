import { Button, Text, View } from '@tarojs/components'
import Taro, { useDidShow } from '@tarojs/taro'
import { useState } from 'react'

import Mascot from '../../components/Mascot'
import { getMe, listSessions } from '../../services/api'
import type { MeData } from '../../types/api'
import { buildEmptyComicSvg, buildStackComicSvg, svgToDataUri } from '../../utils/comic'
import { iconUri } from '../../utils/iconUri'
import './index.scss'

const MENU = [
  { icon: 'record', title: '学习记录', sub: '历次闯关，按时间倒序', bg: 'var(--yellow-l)', url: '/pages/records/index' },
  { icon: 'chart', title: '学习分析', sub: '正确率趋势 · 薄弱知识点 TOP5', bg: 'var(--green-l)', url: '/pages/analysis/index' },
  { icon: 'erase', title: '错题本', sub: '答错自动收录，按主题查看', bg: 'var(--red-l)', url: '/pages/wrongbook/index' }
]

export default function Mine() {
  const [me, setMe] = useState<MeData | null>(null)
  const [comicUri, setComicUri] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = async () => {
    setError('')
    try {
      const data = await getMe()
      setMe(data)
      // 底部漫画：有闯关记录时展示档案堆叠卡（最近 3 个主题），否则展示空态插画
      if (data.stats.totalSessions > 0) {
        try {
          const recent = await listSessions(3)
          const labels = Array.from(new Set(recent.items.map((it) => it.topic)))
          setComicUri(svgToDataUri(buildStackComicSvg(labels)))
        } catch {
          setComicUri(svgToDataUri(buildStackComicSvg([])))
        }
      } else {
        setComicUri(svgToDataUri(buildEmptyComicSvg()))
      }
    } catch (e) {
      setError((e as Error).message || '加载失败，请重试')
    } finally {
      setLoading(false)
    }
  }

  useDidShow(() => {
    load()
  })

  const open = (url: string) => {
    Taro.navigateTo({ url })
  }

  const wrongCount = me?.stats.wrongCount ?? 0
  const quota = me?.quota

  return (
    <View className="mine-page">
      <View className="mine-body">
        <View className="row">
          <View className="avatar">
            <Mascot cast="dan" mood="idle" size="xs" />
          </View>
          <View className="row__main">
            <View className="row__t mine-user__t">{me?.user.nickname || '微信用户'}</View>
            <View className="row__s">静默登录 · 无需注册</View>
          </View>
        </View>

        {loading && !me ? (
          <Text className="small muted center">加载中…</Text>
        ) : error && !me ? (
          <View className="stack stack--6">
            <Text className="small muted">{error}</Text>
            <Button className="btn btn--block" onClick={load}>
              重试
            </Button>
          </View>
        ) : me ? (
          <>
            <View className="kpi">
              <View className="kpi__cell">
                <Text className="kpi__b">{me.stats.totalSessions}</Text>
                <Text className="kpi__s">累计闯关</Text>
              </View>
              <View className="kpi__cell">
                <Text className="kpi__b">{me.stats.totalAnswers}</Text>
                <Text className="kpi__s">累计答题</Text>
              </View>
              <View className="kpi__cell">
                <Text className="kpi__b">{me.stats.correctRate}%</Text>
                <Text className="kpi__s">总正确率</Text>
              </View>
            </View>

            <View className="stack stack--6">
              {MENU.map((m) => (
                <View key={m.title} className="row" onClick={() => open(m.url)}>
                  <View className="row__ic" style={{ background: m.bg }}>
                    <View className="row__ic-img" style={{ backgroundImage: iconUri(m.icon) }} />
                  </View>
                  <View className="row__main">
                    <View className="row__t">{m.title}</View>
                    <View className="row__s">{m.sub}</View>
                  </View>
                  {m.title === '错题本' && wrongCount > 0 ? (
                    <Text className="tag tag--no">{wrongCount} 道</Text>
                  ) : null}
                  <View className="row__go" style={{ backgroundImage: iconUri('chevron', '#8A8376') }} />
                </View>
              ))}
            </View>
          </>
        ) : null}

        <View className="mine-comic">
          {comicUri ? <View className="mine-comic__img" style={{ backgroundImage: comicUri }} /> : null}
          <Text className="center small muted">
            {(me?.stats.totalSessions ?? 0) > 0
              ? `${me?.stats.totalSessions} 次闯关 · 让档案继续厚起来`
              : '闯第一关，让档案厚起来'}
          </Text>
          <Text className="center small muted">
            今日剩余 {quota ? quota.remaining : 3} / {quota ? quota.limit : 3} 组
          </Text>
        </View>
      </View>
    </View>
  )
}
