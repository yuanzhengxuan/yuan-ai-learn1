import { Button, Text, View } from '@tarojs/components'
import Taro, { useLoad } from '@tarojs/taro'
import { useEffect, useRef, useState } from 'react'

import Mascot from '../../components/Mascot'
import { ApiError, getSession, submitAnswer } from '../../services/api'
import type { AnswerData, SessionData } from '../../types/api'
import { getSessionId } from '../../utils/storage'
import './index.scss'

const DIFF_LABELS: Record<string, string> = { easy: '基础', medium: '中等', hard: '进阶' }

function fmtTime(ms: number): string {
  const s = Math.max(0, Math.floor(ms / 1000))
  const mm = String(Math.floor(s / 60)).padStart(2, '0')
  const ss = String(s % 60).padStart(2, '0')
  return `${mm}:${ss}`
}

export default function Quiz() {
  const [session, setSession] = useState<SessionData | null>(null)
  const [index, setIndex] = useState(0)
  const [selected, setSelected] = useState<string | null>(null)
  const [result, setResult] = useState<AnswerData | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [resumed, setResumed] = useState(false)
  const [tick, setTick] = useState(0)
  const qStartAt = useRef(Date.now())

  useLoad(() => {
    const sid = getSessionId()
    if (!sid) {
      Taro.redirectTo({ url: '/pages/index/index' })
      return
    }
    init(sid)
  })

  useEffect(() => {
    const timer = setInterval(() => setTick((t) => t + 1), 1000)
    return () => clearInterval(timer)
  }, [])

  const init = async (sid: string) => {
    try {
      const s = await getSession(sid)
      setSession(s)
      const answeredIds = new Set(s.answers.map((a) => a.questionId))
      let idx = s.questions.findIndex((q) => !answeredIds.has(q.id))
      if (idx === -1) idx = Math.max(0, s.questions.length - 1)
      setIndex(idx)
      qStartAt.current = Date.now()
      const q = s.questions[idx]
      if (s.answers.length > 0 && q && q.correct === undefined) {
        setResumed(true)
        Taro.showToast({ title: `已恢复，继续第 ${idx + 1} 题`, icon: 'none' })
      }
      if (q && q.correct !== undefined) {
        setResult({
          questionId: q.id,
          correct: !!q.correct,
          correctKey: q.correctKey || '',
          explanation: q.explanation || '',
          knowledgePoint: q.knowledgePoint || '',
          answeredCount: s.answers.length,
          total: s.actualCount,
          isLast: idx >= s.actualCount - 1
        })
      }
    } catch (e) {
      if (e instanceof ApiError && (e.code === 'NOT_FOUND' || e.code === 'FORBIDDEN')) {
        Taro.redirectTo({ url: '/pages/index/index' })
      } else {
        Taro.showToast({ title: (e as Error).message || '加载失败，请重试', icon: 'none' })
      }
    }
  }

  if (!session) {
    return <View className="quiz-page" />
  }

  const total = session.actualCount
  const q = session.questions[index]
  if (!q) {
    return <View className="quiz-page" />
  }

  const answeredMap = new Map(session.answers.map((a) => [a.questionId, a]))
  const baseMs = session.answers.reduce((sum, a) => sum + a.elapsedMs, 0)
  const liveMs = result ? baseMs : baseMs + (Date.now() - qStartAt.current)
  void tick

  const onSelect = (key: string) => {
    if (result || submitting) return
    setSelected(key)
  }

  const onSubmit = async () => {
    if (!selected || result || submitting) return
    setSubmitting(true)
    try {
      const elapsedMs = Date.now() - qStartAt.current
      const data = await submitAnswer(session.sessionId, {
        questionId: q.id,
        selectedKey: selected,
        elapsedMs
      })
      setResult(data)
      setSession((prev) =>
        prev
          ? {
              ...prev,
              answers: [
                ...prev.answers,
                {
                  questionId: q.id,
                  selectedKey: selected,
                  elapsedMs,
                  correct: data.correct
                }
              ],
              questions: prev.questions.map((item) =>
                item.id === q.id
                  ? {
                      ...item,
                      selectedKey: selected,
                      correct: data.correct,
                      correctKey: data.correctKey,
                      explanation: data.explanation,
                      knowledgePoint: data.knowledgePoint,
                      elapsedMs
                    }
                  : item
              )
            }
          : prev
      )
    } catch (e) {
      Taro.showToast({ title: (e as Error).message || '提交失败，请重试', icon: 'none' })
    } finally {
      setSubmitting(false)
    }
  }

  const onNext = () => {
    if (!result) return
    if (result.isLast) {
      Taro.redirectTo({ url: '/pages/report/index' })
      return
    }
    const ni = index + 1
    const nq = session.questions[ni]
    setIndex(ni)
    setSelected(null)
    qStartAt.current = Date.now()
    if (nq && nq.correct !== undefined) {
      setResult({
        questionId: nq.id,
        correct: !!nq.correct,
        correctKey: nq.correctKey || '',
        explanation: nq.explanation || '',
        knowledgePoint: nq.knowledgePoint || '',
        answeredCount: session.answers.length,
        total,
        isLast: ni >= total - 1
      })
    } else {
      setResult(null)
    }
  }

  const optionCls = (key: string): string => {
    const base = q.type === 'judge' ? 'opt opt--judge' : 'opt'
    if (!result) return selected === key ? `${base} opt--selected` : base
    if (key === result.correctKey) return `${base} opt--correct`
    if (key === selected) return `${base} opt--wrong`
    return `${base} opt--dim`
  }

  const buttonDisabled = !result && !selected
  const buttonText = !result
    ? selected
      ? submitting
        ? '提交中…'
        : '提交答案'
      : '选一个答案'
    : result.isLast
      ? '查看闯关报告'
      : '下一题'

  return (
    <View className="quiz-page">
      <View className="quiz-body">
        <View className="quiztop">
          <View className="rowline">
            <Text className="b">
              第 {index + 1} / {total} 题
            </Text>
            <Text className="timer">⏱ {fmtTime(liveMs)}</Text>
          </View>
          <View className="panels">
            {session.questions.map((item, i) => {
              const ans = answeredMap.get(item.id)
              let cls = 'panels__i'
              if (ans) cls += ans.correct ? ' panels__i--ok' : ' panels__i--no'
              else if (i === index) cls += ' panels__i--cur'
              return <View key={item.id} className={cls} />
            })}
          </View>
          {!result && (
            <View className="rowline">
              <Text className="small muted">{session.topic}</Text>
              <Text className="tag tag--mid">{DIFF_LABELS[session.difficulty] || '中等'}</Text>
            </View>
          )}
        </View>

        {resumed && (
          <View className="banner banner--info">
            <Text className="banner__ic">↻</Text>
            <Text className="banner__txt">上次答到第 {index + 1} 题，进度已恢复</Text>
          </View>
        )}
        {session.actualCount < session.requestedCount && (
          <View className="banner">
            <Text className="banner__ic">i</Text>
            <Text className="banner__txt">
              本次生成 <Text className="b">{session.actualCount} / {session.requestedCount}</Text> 题，按 {session.actualCount} 题继续闯关（不虚构补齐）
            </Text>
          </View>
        )}

        <View className={`hd hd--paper${result ? ' hd--tight' : ''}`}>
          <View className="qstem">
            <Text className={`tag ${q.type === 'judge' ? 'tag--judge' : 'tag--type'}`}>
              {q.type === 'judge' ? '判断' : '单选'}
            </Text>
            <Text>{q.stem}</Text>
          </View>
        </View>

        <View className="opts">
          {q.options.map((opt) => {
            const cls = optionCls(opt.key)
            const isCorrect = result && opt.key === result.correctKey
            const isWrong = result && opt.key === selected && !result.correct
            return (
              <View key={opt.key} className={cls} onClick={() => onSelect(opt.key)}>
                <Text className="opt__key">{opt.key}</Text>
                <Text className="opt__txt">{opt.text}</Text>
                {q.type === 'judge' && (
                  <Text className="opt--judge__small">{opt.key === 'A' ? '✓' : '✗'}</Text>
                )}
                {isCorrect && <Text className="opt__mk">✓</Text>}
                {isWrong && <Text className="opt__mk">✗</Text>}
              </View>
            )
          })}
        </View>

        {result && (
          <View className={`hd result ${result.correct ? 'hd--green-l' : 'hd--red-l'}`}>
            <Mascot
              cast={result.correct ? 'dan' : 'pi'}
              mood={result.correct ? (result.isLast ? 'cheer' : 'happy') : 'symp'}
              size="xs"
              className="result__mascot"
            />
            <View className="grow">
              <View className="rowline">
                <Text className="h3">
                  {result.correct ? (
                    <>
                      {result.isLast ? '最后一题，' : ''}
                      <Text className="hl-g">答对</Text>啦！
                    </>
                  ) : (
                    '哎呀，选错啦'
                  )}
                </Text>
                {result.correct ? (
                  <Text className="tag">知识点 · {result.knowledgePoint}</Text>
                ) : (
                  <Text className="pen">
                    正确答案：<Text className="b">{result.correctKey}</Text>
                  </Text>
                )}
              </View>
              <View className="result__txt">{result.explanation}</View>
            </View>
          </View>
        )}

        <View className="mt-auto">
          <Button
            className={`btn btn--block ${buttonDisabled ? 'btn--disabled' : 'btn--primary'}`}
            disabled={buttonDisabled || submitting}
            onClick={result ? onNext : onSubmit}
          >
            {buttonText}
          </Button>
        </View>
      </View>
    </View>
  )
}
