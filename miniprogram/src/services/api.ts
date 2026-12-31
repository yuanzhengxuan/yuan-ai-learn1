import Taro from '@tarojs/taro'

import type {
  AnswerData,
  ApiEnvelope,
  LoginData,
  MeData,
  RecordListData,
  ReportData,
  SessionData,
  ShareData,
  StartQuizData,
  StartQuizRequest,
  StatsData,
  UserProfile,
  WrongDetailData,
  WrongListData
} from '../types/api'
import { getToken, setToken } from '../utils/storage'

export const API_BASE_URL = 'http://127.0.0.1:8000/api/v1'
export const API_ORIGIN = API_BASE_URL.replace(/\/api\/v1\/?$/, '')
const WATCHDOG_MS = 45000

export class ApiError extends Error {
  code: string
  retryable: boolean
  statusCode: number

  constructor(code: string, message: string, retryable = false, statusCode = 0) {
    super(message)
    this.code = code
    this.retryable = retryable
    this.statusCode = statusCode
  }
}

interface RequestOptions {
  method?: 'GET' | 'POST' | 'PATCH' | 'DELETE'
  data?: unknown
  auth?: boolean
  timeoutMs?: number
}

async function rawRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = 'GET', data, auth = true, timeoutMs = WATCHDOG_MS } = options
  const header: Record<string, string> = { 'Content-Type': 'application/json' }
  if (auth) {
    const token = getToken()
    if (token) header.Authorization = `Bearer ${token}`
  }
  let resp: Taro.request.SuccessCallbackResult<ApiEnvelope<T>>
  try {
    resp = await Taro.request<ApiEnvelope<T>>({
      url: `${API_BASE_URL}${path}`,
      method,
      data: data as Taro.request.Option['data'],
      header,
      timeout: timeoutMs
    })
  } catch (err) {
    const msg = String((err as { errMsg?: string })?.errMsg || '')
    if (/timeout/i.test(msg)) {
      throw new ApiError('NETWORK_TIMEOUT', '网络开小差了，请稍后再试', true)
    }
    throw new ApiError('NETWORK_ERROR', '网络开小差了，请检查网络后重试', true)
  }
  const body = resp.data
  if (body && body.ok) {
    return body.data as T
  }
  const err = body?.error
  throw new ApiError(err?.code || 'INTERNAL', err?.message || '服务开小差了，请稍后再试', !!err?.retryable, resp.statusCode)
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { auth = true } = options
  // 首次进入页面时本地可能还没有 token：先静默登录，避免先发一次 401 探测
  if (auth && !getToken()) {
    await login()
  }
  try {
    return await rawRequest<T>(path, options)
  } catch (err) {
    // 401 静默重新登录并重试 1 次（token 过期 / 失效）
    if (auth && err instanceof ApiError && err.code === 'UNAUTHORIZED') {
      await login()
      return await rawRequest<T>(path, options)
    }
    throw err
  }
}

let loginPromise: Promise<LoginData> | null = null

export async function login(): Promise<LoginData> {
  // 并发去重：多个请求同时发现无 token / 401 时只发起一次登录
  if (loginPromise) return loginPromise
  loginPromise = doLogin().finally(() => {
    loginPromise = null
  })
  return loginPromise
}

async function doLogin(): Promise<LoginData> {
  // H5 预览环境没有微信登录能力，直接用 dev code；小程序端走 Taro.login()
  let code = 'dev-code'
  if (Taro.getEnv() !== Taro.ENV_TYPE.WEB) {
    const res = await Taro.login()
    code = res.code || 'dev-code'
  }
  const data = await rawRequest<LoginData>('/auth/wx-login', {
    method: 'POST',
    data: { code },
    auth: false
  })
  setToken(data.token)
  return data
}

export function startQuiz(payload: StartQuizRequest): Promise<StartQuizData> {
  return request<StartQuizData>('/quiz/start', { method: 'POST', data: payload })
}

export function submitAnswer(
  sessionId: string,
  payload: { questionId: string; selectedKey: string; elapsedMs: number }
): Promise<AnswerData> {
  return request<AnswerData>(`/quiz/${sessionId}/answer`, { method: 'POST', data: payload })
}

export function getReport(sessionId: string): Promise<ReportData> {
  return request<ReportData>(`/quiz/${sessionId}/report`, { method: 'POST', data: {} })
}

export function getSession(sessionId: string): Promise<SessionData> {
  return request<SessionData>(`/sessions/${sessionId}`)
}

export function getMe(): Promise<MeData> {
  return request<MeData>('/users/me')
}

export function getStats(): Promise<StatsData> {
  return request<StatsData>('/users/me/stats')
}

export function listSessions(limit = 20, cursor?: string): Promise<RecordListData> {
  const q = cursor ? `?limit=${limit}&cursor=${encodeURIComponent(cursor)}` : `?limit=${limit}`
  return request<RecordListData>(`/sessions${q}`)
}

export function getWrongQuestions(): Promise<WrongListData> {
  return request<WrongListData>('/wrong-questions')
}

export function getWrongDetail(sessionId: string, questionId: string): Promise<WrongDetailData> {
  return request<WrongDetailData>(`/wrong-questions/${sessionId}/${questionId}`)
}

export function removeWrongQuestions(
  items: Array<{ sessionId: string; questionId: string }>
): Promise<{ removed: number }> {
  return request<{ removed: number }>('/wrong-questions/remove', { method: 'POST', data: { items } })
}

export function createShare(sessionId: string): Promise<{ shareId: string }> {
  return request<{ shareId: string }>(`/sessions/${sessionId}/share`, { method: 'POST', data: {} })
}

export function getShare(shareId: string): Promise<ShareData> {
  return request<ShareData>(`/share/${shareId}`, { auth: false })
}

export function deleteSession(sessionId: string): Promise<{ deleted: boolean }> {
  return request<{ deleted: boolean }>(`/sessions/${sessionId}`, { method: 'DELETE' })
}

export function updateProfile(payload: {
  nickname?: string
  avatarUrl?: string
}): Promise<{ user: UserProfile }> {
  return request<{ user: UserProfile }>('/users/me', { method: 'PATCH', data: payload })
}

export async function uploadAvatar(filePath: string): Promise<{ avatarUrl: string }> {
  if (!getToken()) {
    await login()
  }
  const send = () =>
    Taro.uploadFile({
      url: `${API_BASE_URL}/users/me/avatar`,
      filePath,
      name: 'file',
      header: { Authorization: `Bearer ${getToken()}` },
      timeout: WATCHDOG_MS,
      // Taro H5 的 uploadFile 默认携带 credentials；开发 CORS 为 allow-origin:* 时会被浏览器拦截。
      withCredentials: false
    })

  let resp: Awaited<ReturnType<typeof send>>
  try {
    resp = await send()
    if (resp.statusCode === 401) {
      await login()
      resp = await send()
    }
  } catch {
    throw new ApiError('NETWORK_ERROR', '头像上传失败，请检查网络后重试', true)
  }

  let body: ApiEnvelope<{ avatarUrl: string }> | null = null
  try {
    body = JSON.parse(resp.data) as ApiEnvelope<{ avatarUrl: string }>
  } catch {
    body = null
  }
  if (body?.ok && body.data) {
    return body.data
  }
  const err = body?.error
  throw new ApiError(
    err?.code || 'INTERNAL',
    err?.message || '头像上传失败，请重试',
    !!err?.retryable,
    resp.statusCode
  )
}

/** 后端上传头像返回站内路径；外部头像 URL、临时文件路径保持原样。 */
export function resolveAssetUrl(url: string): string {
  if (!url) return ''
  if (url.startsWith('/uploads/')) return `${API_ORIGIN}${url}`
  return url
}
