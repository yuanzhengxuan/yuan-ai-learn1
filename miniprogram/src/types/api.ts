export type Difficulty = 'easy' | 'medium' | 'hard'
export type QuestionType = 'single' | 'judge'

export interface ApiEnvelope<T> {
  ok: boolean
  data?: T
  error?: { code: string; message: string; retryable: boolean }
}

export interface UserProfile {
  userId: string
  nickname: string
  avatarUrl: string
}

export interface QuotaInfo {
  limit: number
  used: number
  remaining: number
  resetAt: string
}

export interface StatsOverview {
  totalSessions: number
  totalAnswers: number
  correctRate: number
  wrongCount: number
}

export interface LoginData {
  token: string
  expiresIn: number
  user?: UserProfile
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

export type QuizSource = 'topic' | 'weak_points'

export interface StartQuizRequest {
  requestId: string
  topic: string
  difficulty: Difficulty
  count: 5 | 10
  source?: QuizSource
  knowledgePoints?: string[]
}

export interface StartQuizData {
  sessionId: string
  status: string
  actualCount: number
  total: number
  questions: QuestionItem[]
  disclaimer?: null
  quota?: QuotaInfo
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
  requestedCount: number
  source: QuizSource
  knowledgePoints: string[]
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

export interface MeData {
  user: UserProfile
  stats: StatsOverview
  quota: QuotaInfo
}

export interface TrendPoint {
  sessionId: string
  scorePct: number
  finishedAt: string
}

export interface KnowledgeTrend {
  knowledgePoint: string
  points: TrendPoint[]
}

export interface StatsData {
  stats: StatsOverview
  trend: TrendPoint[]
  weakPoints: WeakPoint[]
  knowledgeTrends: KnowledgeTrend[]
}

export interface RecordItem {
  sessionId: string
  topic: string
  difficulty: Difficulty
  total: number
  correctCount: number
  scorePct: number
  durationMs: number
  finishedAt: string
}

export interface RecordListData {
  items: RecordItem[]
  nextCursor: string | null
}

export interface WrongItem {
  sessionId: string
  questionId: string
  stem: string
  selectedKey: string
  correctKey: string
  correctText: string
  knowledgePoint: string
  wrongCount: number
  answeredAt: string
}

export interface WrongGroup {
  topic: string
  count: number
  items: WrongItem[]
}

export interface WrongListData {
  totalWrong: number
  topicCount: number
  groups: WrongGroup[]
}

export interface WrongDetailData {
  sessionId: string
  questionId: string
  topic: string
  type: QuestionType
  stem: string
  options: OptionItem[]
  selectedKey: string
  correctKey: string
  correct: boolean
  explanation: string
  knowledgePoint: string
  wrongCount: number
  answeredAt: string
}

export interface ShareData {
  shareId: string
  nickname: string
  topic: string
  difficulty: Difficulty
  total: number
  correctCount: number
  scorePct: number
  durationMs: number
  finishedAt: string
  summary: string[]
  summarySource: 'ai' | 'fallback'
}
