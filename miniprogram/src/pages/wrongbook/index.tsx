import { Button, Text, View } from '@tarojs/components'
import Taro, { useDidShow } from '@tarojs/taro'
import { useState } from 'react'

import Mascot from '../../components/Mascot'
import { getWrongQuestions, removeWrongQuestions } from '../../services/api'
import type { WrongItem, WrongListData } from '../../types/api'
import RetrainSheet from '../../components/RetrainSheet'
import { iconUri } from '../../utils/iconUri'
import './index.scss'

const keyOf = (item: WrongItem) => `${item.sessionId}/${item.questionId}`

export default function WrongBook() {
  const [data, setData] = useState<WrongListData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [sheetOpen, setSheetOpen] = useState(false)
  const [expanded, setExpanded] = useState<string[]>([])
  const [managing, setManaging] = useState(false)
  const [selected, setSelected] = useState<string[]>([])
  const [removing, setRemoving] = useState(false)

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

  const allKps = Array.from(new Set(d.groups.flatMap((g) => g.items.map((i) => i.knowledgePoint))))
  const allItems = d.groups.flatMap((g) => g.items)
  const allSelected = allItems.length > 0 && selected.length === allItems.length
  const toggleGroup = (topic: string) => {
    setExpanded((prev) => (prev.includes(topic) ? prev.filter((item) => item !== topic) : [...prev, topic]))
  }

  const toggleManage = () => {
    if (removing) return
    setManaging((prev) => !prev)
    setSelected([])
  }

  const toggleSelect = (item: WrongItem) => {
    if (removing) return
    const key = keyOf(item)
    setSelected((prev) => (prev.includes(key) ? prev.filter((value) => value !== key) : [...prev, key]))
  }

  const toggleAll = () => {
    if (removing) return
    setSelected(allSelected ? [] : allItems.map(keyOf))
  }

  const removeSelected = async () => {
    if (!selected.length || removing) return
    const targets = allItems.filter((item) => selected.includes(keyOf(item)))
    const modal = await Taro.showModal({
      title: '移除错题',
      content: `从错题本移除 ${targets.length} 道错题。不会删除学习记录和报告，学习分析保持不变；以后再次答错会重新收录。`,
      confirmText: '移除',
      confirmColor: '#B8321F',
      cancelText: '再想想'
    })
    if (!modal.confirm) return
    setRemoving(true)
    try {
      const result = await removeWrongQuestions(
        targets.map((item) => ({ sessionId: item.sessionId, questionId: item.questionId }))
      )
      setSelected([])
      setManaging(false)
      Taro.showToast({ title: result.removed ? `已移除 ${result.removed} 道` : '已更新', icon: 'success' })
      await load()
    } catch (e) {
      Taro.showToast({ title: (e as Error).message || '移除失败，请重试', icon: 'none' })
    } finally {
      setRemoving(false)
    }
  }

  return (
    <View className="wb-page">
      <View className={`wb-body${managing ? ' wb-body--manage' : ''}`}>
        <View className="rowline">
          <View className="grow">
            <Text className="b">{d.totalWrong} 道错题 · {d.topicCount} 个主题</Text>
            <View className="small muted">按主题分组</View>
          </View>
          <View className="wb-head-actions">
            <Text className="chip" onClick={toggleManage}>
              {managing ? '完成' : '管理'}
            </Text>
            <Mascot cast="pi" mood="fix" size="xs" />
          </View>
        </View>

        {managing ? (
          <View className="rowline wb-manage-line">
            <Text className="small muted">
              已选 {selected.length} / {allItems.length} 道
            </Text>
            <Text className="chip" onClick={toggleAll}>
              {allSelected ? '取消全选' : '全选'}
            </Text>
          </View>
        ) : null}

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
                  {g.items.map((it) => {
                    const selectedRow = selected.includes(keyOf(it))
                    return (
                      <View
                        key={keyOf(it)}
                        className={`hd hd--tight wb-item${selectedRow ? ' wb-item--selected' : ''}`}
                        onClick={() => {
                          if (removing) return
                          if (managing) {
                            toggleSelect(it)
                            return
                          }
                          Taro.navigateTo({ url: `/pages/wrong-detail/index?sessionId=${it.sessionId}&questionId=${it.questionId}` })
                        }}
                      >
                        {managing ? (
                          <View className={`wb-check${selectedRow ? ' wb-check--on' : ''}`}>
                            {selectedRow ? <Text className="wb-check__mark">✓</Text> : null}
                          </View>
                        ) : null}
                        <View className="grow">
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
                      </View>
                    )
                  })}
                </View>
              ) : null}
            </View>
          )
        })}

        <Text className="small muted center">{managing ? '点卡片选择要移除的错题' : '点卡片看解析'}</Text>

        {managing ? null : (
          <Button className="btn btn--primary btn--block" onClick={() => setSheetOpen(true)}>
            再练这些错题的知识点
          </Button>
        )}
      </View>

      {managing ? (
        <View className="wb-manage-bar">
          <Button
            className={`btn btn--danger btn--block${selected.length && !removing ? '' : ' btn--disabled'}`}
            disabled={!selected.length || removing}
            loading={removing}
            onClick={removeSelected}
          >
            {removing ? '移除中…' : `移除所选（${selected.length}）`}
          </Button>
        </View>
      ) : null}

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
