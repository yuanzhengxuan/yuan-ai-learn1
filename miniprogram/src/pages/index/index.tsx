import { Button, Text, Textarea, View } from '@tarojs/components'
import Taro, { useDidShow } from '@tarojs/taro'
import { useEffect, useState } from 'react'

import ComicSteps from '../../components/ComicSteps'
import Mascot from '../../components/Mascot'
import { ApiError, getMe, login } from '../../services/api'
import type { Difficulty, QuotaInfo } from '../../types/api'
import { getDraft, getDraftConfig, getToken, setDraft, setDraftConfig } from '../../utils/storage'
import './index.scss'

const SUGGESTIONS = ['TCP 三次握手', '教资·皮亚杰认知发展', '光合作用的暗反应']
const MAX_LEN = 500
const HAS_TEXT_RE = /[A-Za-z0-9\u4e00-\u9fff]/

function validate(value: string): string {
  const t = value.trim()
  if (!t) return ''
  if (t.length > MAX_LEN) return `超过 ${MAX_LEN} 字啦，精简一下呗`
  if (!HAS_TEXT_RE.test(t)) return '别全是符号呀，写两个字呗'
  return ''
}

function bubbleTextForError(error: string): string {
  if (error.includes('符号')) return '光有符号，我没法出题呀'
  if (error.includes('字啦')) return '写短一点，我更好出题'
  return '先写点想学的内容吧'
}

export default function Index() {
  const [topic, setTopic] = useState('')
  const [difficulty, setDifficulty] = useState<Difficulty>('medium')
  const [count, setCount] = useState<5 | 10>(5)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [quota, setQuota] = useState<QuotaInfo | null>(null)

  const refreshQuota = async () => {
    if (!getToken()) return
    try {
      const me = await getMe()
      setQuota(me.quota)
    } catch {
      // 额度展示失败不影响主流程
    }
  }

  useDidShow(() => {
    refreshQuota()
  })

  useEffect(() => {
    const draft = getDraft() || getDraftConfig()?.topic || ''
    if (draft) {
      setTopic(draft)
      setError(validate(draft))
    }
  }, [])

  const onInput = (value: string) => {
    setTopic(value)
    setDraft(value)
    setError(validate(value))
  }

  const onStart = async () => {
    if (loading) return
    const trimmed = topic.trim()
    if (!trimmed) {
      setError('先写点想学的内容吧，一句话也行')
      return
    }
    const v = validate(topic)
    if (v) {
      setError(v)
      return
    }
    setLoading(true)
    try {
      if (!getToken()) {
        await login()
      }
      const me = await getMe()
      if (me.quota.remaining <= 0) {
        Taro.showToast({ title: `今日 ${me.quota.limit} 组额度已用完，明天再来`, icon: 'none' })
        setQuota(me.quota)
        return
      }
      setDraft(trimmed)
      setDraftConfig({ topic: trimmed, difficulty, count })
      Taro.navigateTo({ url: '/pages/generating/index' })
    } catch (e) {
      if (e instanceof ApiError && e.code === 'QUOTA_EXCEEDED') {
        Taro.showToast({ title: e.message, icon: 'none' })
        refreshQuota()
        return
      }
      Taro.showToast({ title: (e as Error).message || '登录开小差了，请重试', icon: 'none' })
    } finally {
      setLoading(false)
    }
  }

  const hasError = !!error
  const buttonDisabled = hasError || loading

  return (
    <View className="index-page">
      <View className="index-body">
        <View className="hero">
          <Mascot cast={hasError ? 'pi' : 'dan'} mood={hasError ? 'symp' : 'idle'} size="s" />
          {hasError ? (
            <View className="bubble bubble--red hero__bubble">{bubbleTextForError(error)}</View>
          ) : (
            <View className="bubble hero__bubble">
              <View>
                今天想学<Text className="hl-y">点啥</Text>？
              </View>
              <View className="small muted bubble__sub">写一句话，我来出题</View>
            </View>
          )}
        </View>

        <View className={`ruled ruled--sm${hasError ? ' ruled--err' : ''}`}>
          <Textarea
            className="ruled__ta"
            value={topic}
            maxlength={MAX_LEN}
            placeholder="我想学……（一句话或一段话）"
            placeholderStyle="color:#8A8376"
            onInput={(e) => onInput(e.detail.value)}
          />
          <Text className="ruled__count">{topic.length} / {MAX_LEN}</Text>
        </View>

        {hasError && (
          <View className="err">
            <Text>⚠</Text>
            <Text>{error}</Text>
          </View>
        )}

        <View className="fieldrow">
          <Text className="lbl">难度</Text>
          <View className="seg">
            <View className={`chip chip--easy${difficulty === 'easy' ? ' chip--on' : ''}`} onClick={() => setDifficulty('easy')}>
              基础
            </View>
            <View className={`chip chip--mid${difficulty === 'medium' ? ' chip--on' : ''}`} onClick={() => setDifficulty('medium')}>
              中等
            </View>
            <View className={`chip chip--hard${difficulty === 'hard' ? ' chip--on' : ''}`} onClick={() => setDifficulty('hard')}>
              进阶
            </View>
          </View>
        </View>

        <View className="fieldrow">
          <Text className="lbl">题量</Text>
          <View className="seg">
            <View className={`chip${count === 5 ? ' chip--on' : ''}`} onClick={() => setCount(5)}>
              5 题
            </View>
            <View className={`chip${count === 10 ? ' chip--on' : ''}`} onClick={() => setCount(10)}>
              10 题
            </View>
          </View>
        </View>

        <View>
          <Text className="lbl lbl--auto">没想好？试试：</Text>
          <View className="flow flow--suggest">
            {SUGGESTIONS.map((s) => (
              <View key={s} className="chip chip--ghost" onClick={() => onInput(s)}>
                {s}
              </View>
            ))}
          </View>
        </View>

        <View className="comic-wrap">
          <ComicSteps />
        </View>

        <View className="mt-auto stack stack--6">
          <Button
            className={`btn btn--primary btn--block${buttonDisabled ? ' btn--disabled' : ''}`}
            disabled={buttonDisabled}
            onClick={onStart}
          >
            {loading ? '开闯中…' : '开始闯关'}
          </Button>
          {!hasError && (
            <Text className="center small muted">
              免登录 · 今日剩余 {quota ? quota.remaining : 3} / {quota ? quota.limit : 3} 组
            </Text>
          )}
        </View>
      </View>
    </View>
  )
}
