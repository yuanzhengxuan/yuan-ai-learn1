import { Button, Text, View } from '@tarojs/components'
import Taro, { useDidShow } from '@tarojs/taro'
import { useState } from 'react'

import Mascot from '../../components/Mascot'
import { getWrongQuestions } from '../../services/api'
import type { WrongListData } from '../../types/api'
import RetrainSheet from '../../components/RetrainSheet'
import { iconUri } from '../../utils/iconUri'
import './index.scss'

export default function WrongBook() {
  const [data, setData] = useState<WrongListData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [sheetOpen, setSheetOpen] = useState(false)
  const [expanded, setExpanded] = useState<string[]>([])

  const load = async () => {
    setLoading(true)
    setError('')
    try {
      setData(await getWrongQuestions())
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
      <View className="wb-page">
        <View className="wb-body wb-center">
          <Text className="h1">加载中…</Text>
        </View>
      </View>
    )
  }

  if (error) {
    return (
      <View className="wb-page">
        <View className="wb-body wb-center">
          <Text className="h1">加载失败</Text>
          <Text className="small muted">{error}</Text>
          <Button className="btn btn--primary btn--block" onClick={load}>
            重试
          </Button>
        </View>
      </View>
    )
  }

  const d = data as WrongListData

  if (d.totalWrong === 0) {
    return (
      <View className="wb-page">
        <View className="wb-body wb-center">
          <Mascot cast="pi" mood="idle" size="xl" />
          <View className="h1" style={{ marginTop: '10px' }}>
            错题本<Text className="hl-g">空空如也</Text>，太厉害了！
          </View>
          <Text className="small muted">答错的题会自动收进来，按主题排好</Text>
          <Button
            className="btn btn--primary rec-empty-btn"
            onClick={() => Taro.switchTab({ url: '/pages/index/index' })}
          >
            去闯一关
          </Button>
        </View>
      </View>
    )
  }

  const allKps = Array.from(new Set(d.groups.flatMap((g) => g.items.map((i) => i.knowledgePoint)))).slice(0, 5)
  const toggleGroup = (topic: string) => {
    setExpanded((prev) => (prev.includes(topic) ? prev.filter((item) => item !== topic) : [...prev, topic]))
  }

  return (
    <View className="wb-page">
      <View className="wb-body">
        <View className="rowline">
          <View>
            <Text className="b">{d.totalWrong} 道错题 · {d.topicCount} 个主题</Text>
            <View className="small muted">按主题分组</View>
          </View>
          <Mascot cast="pi" mood="fix" size="xs" />
        </View>

        {d.groups.map((g) => {
          const isOpen = expanded.includes(g.topic)
          return (
            <View key={g.topic} className="wb-group">
              <View className="hd hd--flat hd--tight wb-group-head" onClick={() => toggleGroup(g.topic)}>
                <View className="wb-group__main">
                  <View
                    className={`wb-group__arrow${isOpen ? ' wb-group__arrow--open' : ''}`}
                    style={{ backgroundImage: iconUri('chevron') }}
                  />
                  <Text className="b">{g.topic}</Text>
                </View>
                <Text className="tag tag--no">{g.count} 道</Text>
              </View>
              {isOpen ? (
                <View className="stack stack--6">
                  {g.items.map((it) => (
                    <View
                      key={`${it.sessionId}-${it.questionId}`}
                      className="hd hd--tight"
                      onClick={() =>
                        Taro.navigateTo({ url: `/pages/wrong-detail/index?sessionId=${it.sessionId}&questionId=${it.questionId}` })
                      }
                    >
                      <Text className="small b">{it.stem}</Text>
                      <View className="tiny" style={{ marginTop: '4px' }}>
                        <Text className="pen b">我的答案 {it.selectedKey}</Text>
                        <Text> · </Text>
                        <Text style={{ color: 'var(--green-d)', fontWeight: 800 }}>
                          正确 {it.correctKey} {it.correctText}
                        </Text>
                      </View>
                      <View className="tag tag--no" style={{ marginTop: '5px' }}>
                        {it.knowledgePoint}
                        {it.wrongCount > 1 ? ` · 错 ${it.wrongCount} 次` : ''}
                      </View>
                    </View>
                  ))}
                </View>
              ) : null}
            </View>
          )
        })}

        <Text className="small muted center">点卡片看解析</Text>

        <Button className="btn btn--primary btn--block" onClick={() => setSheetOpen(true)}>
          再练这些错题的知识点
        </Button>
      </View>

      {sheetOpen && (
        <RetrainSheet
          weakPoints={allKps.map((kp, i) => ({ knowledgePoint: kp, wrongCount: i + 1 }))}
          defaultSelected={allKps.slice(0, 2)}
          onClose={() => setSheetOpen(false)}
        />
      )}
    </View>
  )
}
