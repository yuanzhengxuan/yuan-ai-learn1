import Taro from '@tarojs/taro'

import type { Difficulty } from '../types/api'

const TOKEN_KEY = 'yal_token'
const DRAFT_KEY = 'yal_draft'
const DRAFT_CONFIG_KEY = 'yal_draft_config'
const SESSION_KEY = 'yal_session_id'

export interface DraftConfig {
  topic: string
  difficulty: Difficulty
  count: 5 | 10
  source?: 'topic' | 'weak_points'
  knowledgePoints?: string[]
}

export function getToken(): string {
  return Taro.getStorageSync<string>(TOKEN_KEY) || ''
}

export function setToken(token: string): void {
  Taro.setStorageSync(TOKEN_KEY, token)
}

export function clearToken(): void {
  Taro.removeStorageSync(TOKEN_KEY)
}

export function getDraft(): string {
  return Taro.getStorageSync<string>(DRAFT_KEY) || ''
}

export function setDraft(topic: string): void {
  Taro.setStorageSync(DRAFT_KEY, topic)
}

export function getDraftConfig(): DraftConfig | null {
  const raw = Taro.getStorageSync<DraftConfig | string>(DRAFT_CONFIG_KEY)
  if (raw && typeof raw === 'object' && raw.topic) return raw
  return null
}

export function setDraftConfig(cfg: DraftConfig): void {
  Taro.setStorageSync(DRAFT_CONFIG_KEY, cfg)
}

export function getSessionId(): string {
  return Taro.getStorageSync<string>(SESSION_KEY) || ''
}

export function setSessionId(sessionId: string): void {
  Taro.setStorageSync(SESSION_KEY, sessionId)
}
