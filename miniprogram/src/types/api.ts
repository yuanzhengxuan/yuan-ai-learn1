export type Difficulty = 'easy' | 'medium' | 'hard'
export type QuestionType = 'single' | 'judge'

export interface ApiEnvelope<T> {
  ok: boolean
  data?: T
  error?: { code: string; message: string; retryable: boolean }
}

export interface LoginData {
  token: string
  expiresIn: number
}

export interface OptionItem {
  key: string
  text: string
}

export interface QuestionItem {
  id: string
  index: number
  type: QuestionType
  stem: string
  options: OptionItem[]
  selectedKey?: string
  correctKey?: string
  correct?: boolean
  explanation?: string
  knowledgePoint?: string
  elapsedMs?: number
}

export interface StartQuizRequest {
  requestId: string
  topic: string
  difficulty: Difficulty
  count: 5 | 10
}

export interface StartQuizData {
  sessionId: string
  status: string
  actualCount: number
  total: number
  questions: QuestionItem[]
  disclaimer?: null
}

export interface AnswerData {
  questionId: string
  correct: boolean
  correctKey: string
  explanation: string
  knowledgePoint: string
  answeredCount: number
  total: number
  isLast: boolean
}

export interface WeakPoint {
  knowledgePoint: string
  wrongCount: number
}

export interface ReportDetail {
  questionId: string
  index: number
  type: QuestionType
  stem: string
  options: OptionItem[]
  selectedKey: string
  correctKey: string
  correct: boolean
  explanation: string
  knowledgePoint: string
  elapsedMs: number
}

export interface ReportData {
  sessionId: string
  topic: string
  difficulty: Difficulty
  total: number
  correctCount: number
  scorePct: number
  durationMs: number
  summary: string[]
  summarySource: 'ai' | 'fallback'
  weakPoints: WeakPoint[]
  details: ReportDetail[]
  generatedAt: string
  disclaimer?: null
}

export interface SessionData {
  sessionId: string
  status: string
  topic: string
  difficulty: Difficulty
  requestedCount: number
  actualCount: number
  questions: QuestionItem[]
  answers: Array<{ questionId: string; selectedKey: string; elapsedMs: number; correct: boolean }>
  report?: ReportData
}
