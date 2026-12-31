import { Button, Image, Text, View } from '@tarojs/components'
import Taro, { useDidShow } from '@tarojs/taro'
import { useState } from 'react'

import Mascot from '../../components/Mascot'
import ProfileSheet from '../../components/ProfileSheet'
import { getMe, resolveAssetUrl } from '../../services/api'
import type { MeData } from '../../types/api'
import { iconUri } from '../../utils/iconUri'
import './index.scss'

const MENU = [
  { icon: 'record', title: '学习记录', sub: '历次闯关，按时间倒序', bg: 'var(--yellow-l)', url: '/pages/records/index' },
  { icon: 'chart', title: '学习分析', sub: '正确率趋势 · 薄弱知识点 TOP5', bg: 'var(--green-l)', url: '/pages/analysis/index' },
  { icon: 'erase', title: '错题本', sub: '答错自动收录，按主题查看', bg: 'var(--red-l)', url: '/pages/wrongbook/index' }
]

export default function Mine() {
  const [me, setMe] = useState<MeData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [avatarFailed, setAvatarFailed] = useState(false)
  const [profileOpen, setProfileOpen] = useState(false)

  const load = async () => {
    setError('')
    try {
      const data = await getMe()
      setMe(data)
      setAvatarFailed(false)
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
  const avatarUrl = me?.user.avatarUrl || ''
  const showAvatar = !!avatarUrl && !avatarFailed

  return (
    <View className="mine-page">
      <View className="mine-body">
        <View className="row" onClick={() => setProfileOpen(true)}>
          <View className="avatar">
            {showAvatar ? (
              <Image
                className="avatar__img"
                src={resolveAssetUrl(avatarUrl)}
                mode="aspectFill"
                onError={() => setAvatarFailed(true)}
              />
            ) : (
              <Mascot cast="dan" mood="idle" size="xs" />
            )}
          </View>
          <View className="row__main">
            <View className="row__t mine-user__t">{me?.user.nickname || '微信用户'}</View>
            <View className="row__s">静默登录 · 无需注册</View>
          </View>
          <Text className="chip mine-user__edit">编辑</Text>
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
      </View>
      {profileOpen && me ? (
        <ProfileSheet
          user={me.user}
          onClose={() => setProfileOpen(false)}
          onSaved={(user) => {
            setAvatarFailed(false)
            setMe((prev) => (prev ? { ...prev, user } : prev))
          }}
        />
      ) : null}
    </View>
  )
}
