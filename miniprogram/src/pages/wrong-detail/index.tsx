import { Button, Text, View } from '@tarojs/components'
import Taro, { useLoad, useRouter } from '@tarojs/taro'
import { useState } from 'react'

import Mascot from '../../components/Mascot'
import { ApiError, getWrongDetail } from '../../services/api'
import type { WrongDetailData } from '../../types/api'
import { formatFinishedAt } from '../../utils/format'
import RetrainSheet from '../../components/RetrainSheet'
import './index.scss'

export default function WrongDetail() {
  const router = useRouter()
  const sessionId = router.params.sessionId || ''
  const questionId = router.params.questionId || ''
  const [data, setData] = useState<WrongDetailData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [sheetOpen, setSheetOpen] = useState(false)

  const load = async () => {
    if (!sessionId || !questionId) {
      setError('参数缺失')
      setLoading(false)
      return
    }
    setLoading(true)
    setError('')
    try {
      setData(await getWrongDetail(sessionId, questionId))
    } catch (e) {
      if (e instanceof ApiError && (e.code === 'NOT_FOUND' || e.code === 'FORBIDDEN')) {
        Taro.navigateTo({ url: '/pages/wrongbook/index' })
        return
      }
      setError((e as Error).message || '加载失败，请重试')
    } finally {
      setLoading(false)
    }
  }

  useLoad(() => {
    load()
  })

  if (loading) {
    return (
      <View className="wd-page">
        <View className="wd-body wd-center">
          <Text className="h1">加载中…</Text>
        </View>
      </View>
    )
  }

  if (error || !data) {
    return (
      <View className="wd-page">
        <View className="wd-body wd-center">
          <Text className="h1">加载失败</Text>
          <Text className="small muted">{error}</Text>
          <Button className="btn btn--primary btn--block" onClick={load}>
            重试
          </Button>
        </View>
      </View>
    )
  }

  return (
    <View className="wd-page">
      <View className="wd-body">
        <View className="rowline">
          <View className="flow">
            <Text className="tag tag--no">错题</Text>
            <Text className="tag">{data.topic}</Text>
          </View>
          <Text className="small muted">{formatFinishedAt(data.answeredAt)}</Text>
        </View>

        <View className="hd hd--paper">
          <Text className="qstem">
            <Text className={`tag ${data.type === 'judge' ? 'tag--judge' : 'tag--type'}`}>
              {data.type === 'judge' ? '判断' : '单选'}
            </Text>
            {data.stem}
          </Text>
        </View>

        <View className="stack opts">
          {data.options.map((o) => {
            const isWrongPick = o.key === data.selectedKey && !data.correct
            const isCorrect = o.key === data.correctKey
            return (
              <View
                key={o.key}
                className={`opt is-locked${isWrongPick ? ' is-wrong' : isCorrect ? ' is-correct' : ' is-dim'}`}
              >
                <Text className="opt__key">{o.key}</Text>
                <Text className="opt__txt">{o.text}</Text>
                {isWrongPick ? <Text className="opt__mk">✕</Text> : null}
                {isCorrect ? <Text className="opt__mk">✓</Text> : null}
              </View>
            )
          })}
        </View>

        <View className="hd result hd--red-l">
          <Mascot cast="pi" mood="symp" size="s" />
          <View className="grow">
            <View className="rowline">
              <Text className="h3">错在哪</Text>
              <Text className="pen">累计错 {data.wrongCount} 次</Text>
            </View>
            <Text className="small">{data.explanation}</Text>
            <View className="tag tag--no" style={{ marginTop: '6px' }}>
              知识点 · {data.knowledgePoint}
            </View>
          </View>
        </View>

        <Button
          className="btn btn--primary btn--block"
          style={{ marginTop: 'auto' }}
          onClick={() => setSheetOpen(true)}
        >
          针对这个知识点再练
        </Button>
      </View>

      {sheetOpen && (
        <RetrainSheet
          weakPoints={[{ knowledgePoint: data.knowledgePoint, wrongCount: data.wrongCount }]}
          defaultSelected={[data.knowledgePoint]}
          onClose={() => setSheetOpen(false)}
        />
      )}
    </View>
  )
}
