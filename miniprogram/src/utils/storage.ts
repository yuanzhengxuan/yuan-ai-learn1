import Taro from '@tarojs/taro'

const TOKEN_KEY = 'yal_token'
const DRAFT_KEY = 'yal_draft'
const SESSION_KEY = 'yal_session_id'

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

export function getSessionId(): string {
  return Taro.getStorageSync<string>(SESSION_KEY) || ''
}

export function setSessionId(sessionId: string): void {
  Taro.setStorageSync(SESSION_KEY, sessionId)
}
