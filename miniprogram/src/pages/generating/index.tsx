import { Button, Text, View } from '@tarojs/components'
import Taro from '@tarojs/taro'
import { useEffect, useRef, useState } from 'react'

import Mascot from '../../components/Mascot'
import { ApiError, login, startQuiz } from '../../services/api'
import type { Difficulty } from '../../types/api'
import {
  getDraft,
  getDraftConfig,
  getToken,
  setSessionId,
  type DraftConfig
} from '../../utils/storage'
import './index.scss'

type State = 'loading' | 'error' | 'login_error' | 'quota'

const DIFF_LABELS: Record<Difficulty, string> = { easy: '基础', medium: '中等', hard: '进阶' }

export default function Generating() {
  const [state, setState] = useState<State>('loading')
  const [elapsed, setElapsed] = useState(0)
  const [errMsg, setErrMsg] = useState('')
  const started = useRef(false)
  const cfgRef = useRef<DraftConfig>(
    getDraftConfig() || { topic: getDraft() || '', difficulty: 'medium', count: 5 }
  )

  useEffect(() => {
    const timer = setInterval(() => setElapsed((s) => s + 1), 1000)
    return () => clearInterval(timer)
  }, [])

  const run = async () => {
    setState('loading')
    setElapsed(0)
    setErrMsg('')
    try {
      if (!getToken()) {
        await login()
      }
    } catch {
      setState('login_error')
      return
    }
    try {
      const cfg = cfgRef.current
      const data = await startQuiz({
        requestId: `${Date.now()}-${Math.random().toString(36).slice(2, 10)}`,
        topic: cfg.topic,
        difficulty: cfg.difficulty,
        count: cfg.count,
        ...(cfg.source === 'weak_points'
          ? { source: 'weak_points' as const, knowledgePoints: cfg.knowledgePoints || [] }
          : {})
      })
      setSessionId(data.sessionId)
      Taro.redirectTo({ url: '/pages/quiz/index' })
    } catch (e) {
      if (e instanceof ApiError && e.code === 'LOGIN_FAILED') {
        setState('login_error')
      } else if (e instanceof ApiError && e.code === 'QUOTA_EXCEEDED') {
        setErrMsg(e.message || '今日 3 组额度已用完，明天再来')
        setState('quota')
      } else {
        setErrMsg((e as Error).message || '生成超时了（等了 45 秒）')
        setState('error')
      }
    }
  }

  useEffect(() => {
    if (!started.current) {
      started.current = true
      run()
    }
  }, [])

  const cfg = cfgRef.current

  if (state === 'login_error') {
    return (
      <View className="gen-page">
        <View className="gen-body gen-body--center">
          <Text className="sfx gen-sfx">啊哦！</Text>
          <Mascot cast="dan" mood="ouch" size="l" />
          <View className="hd gen-card">
            <View className="h2 center">登录没成功</View>
            <Text className="center small muted gen-sub">微信登录接口开小差了</Text>
          </View>
          <View className="stack stack--6 gen-foot">
            <Button className="btn btn--primary btn--block" onClick={run}>
              登录失败，点击重试
            </Button>
            <Button className="btn btn--ghost btn--block" onClick={() => Taro.navigateBack()}>
              先返回
            </Button>
          </View>
        </View>
      </View>
    )
  }

  if (state === 'quota') {
    return (
      <View className="gen-page">
        <View className="gen-body gen-body--center">
          <Text className="sfx gen-sfx">叮！</Text>
          <Mascot cast="li" mood="press" size="l" />
          <View className="hd hd--yellow gen-card">
            <View className="h2 center">
              今日额度<Text className="hl-r">用完啦</Text>
            </View>
            <Text className="center small gen-sub">{errMsg || '今日 3 组额度已用完，明天再来'}</Text>
            <Text className="center tiny muted gen-sub">每天 0 点恢复 3 组 · 已生成的记录都还在</Text>
          </View>
          <View className="stack stack--6 gen-foot">
            <Button className="btn btn--primary btn--block" onClick={() => Taro.switchTab({ url: '/pages/mine/index' })}>
              看看我的学习档案
            </Button>
            <Button className="btn btn--ghost btn--block" onClick={() => Taro.switchTab({ url: '/pages/index/index' })}>
              回首页
            </Button>
          </View>
        </View>
      </View>
    )
  }

  if (state === 'error') {
    return (
      <View className="gen-page">
        <View className="gen-body gen-body--center">
          <Text className="sfx gen-sfx">翻车了！</Text>
          <Mascot cast="dan" mood="panic" size="l" />
          <View className="hd hd--red-l gen-card">
            <View className="h2 center">
              哎呀，题目<Text className="hl-r">卡住</Text>了
            </View>
            <Text className="center small gen-sub">{errMsg || '生成超时了（等了 45 秒）'}</Text>
          </View>
          <View className="note note--blue note--flat gen-note">
            已保留你的输入：<Text className="b">{cfg.topic}</Text> · {DIFF_LABELS[cfg.difficulty]} · {cfg.count} 题
          </View>
          <View className="stack stack--6 gen-foot">
            <Button className="btn btn--primary btn--block" onClick={run}>
              重试
            </Button>
            <Button className="btn btn--ghost btn--block" onClick={() => Taro.navigateBack()}>
              返回修改
            </Button>
          </View>
        </View>
      </View>
    )
  }

  return (
    <View className="gen-page">
      <View className="gen-body gen-body--center">
        <Text className="sfx sfx--blue gen-sfx">翻书中…</Text>
        <Mascot cast="dan" mood="think" size="xl" />
        <View className="h1 gen-title">翻书出题中</View>
        <View className="bubble bubble--yellow gen-bubble">正在翻书找资料…</View>
        <Text className="small muted gen-wait">已等待 {elapsed} 秒 · 通常 5–20 秒</Text>
        <View className="flow gen-tags">
          <Text className="tag tag--ok">✓ 拆解</Text>
          <Text className="tag tag--mid">✎ 写题</Text>
          <Text className={`tag${elapsed >= 8 ? '' : ' tag--dim'}`}>🛡 检查</Text>
          <Text className={`tag${elapsed >= 16 ? '' : ' tag--dim'}`}>⚡ 排序</Text>
        </View>
        <View className="gen-foot">
          <Button className="btn btn--block" onClick={() => Taro.navigateBack()}>
            取消并返回
          </Button>
          <Text className="gen-disclaimer">取消后输入内容保留 · 首次使用已静默登录</Text>
        </View>
      </View>
    </View>
  )
}
