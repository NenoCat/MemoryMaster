export interface ContentChunk {
  id: string
  content: string
  keywords: string[]
  tags: string[]
  difficulty: 'easy' | 'medium' | 'hard'
  createdAt: string
}

export interface ContentItem {
  id: string
  title: string
  content: string
  chunks: ContentChunk[]
  tags: string[]
  createdAt: string
  updatedAt: string
}

export interface TrainingQuestion {
  id: string
  contentId: string
  chunkId: string
  mode: 'fill_blank' | 'choice' | 'wrong_book' | 'voice'
  type: 'fill_blank' | 'choice' | 'wrong_book' | 'voice'
  question: string
  options?: string[]
  answer: string
  hints: string[]
  hint?: string
}

export interface TrainingSession {
  id: string
  sessionId?: string
  mode: 'fill_blank' | 'choice' | 'wrong_book' | 'voice'
  contentIds: string[]
  currentQuestionIndex: number
  questions: TrainingQuestion[]
  answers: TrainingAnswer[]
  startTime: string
  endTime?: string
}

export interface TrainingAnswer {
  questionId: string
  userAnswer: string
  score: number
  feedback: string
  answeredAt: string
}

export interface ReviewItem {
  chunkId: string
  content: string
  contentFull: string
  keywords: string[]
  nextReviewAt: string
  reviewCount: number
  retentionRate: number
}

export interface UserProfile {
  userId: string
  learningStyle: 'visual' | 'auditory' | 'reading' | 'mixed'
  memorySpeed: 'fast' | 'medium' | 'slow'
  memoryRetention: 'short' | 'medium' | 'long'
  stability: 'high' | 'medium' | 'low'
  trend: 'up' | 'stable' | 'down'
  weakPoints: string[]
  strengths: string[]
  totalStudyTime: number
  totalQuestions: number
  averageScore: number
}

export interface LearningStats {
  dailyStats: {
    date: string
    studyTime: number
    questionCount: number
    correctRate: number
  }[]
  weeklyStats: {
    week: string
    studyTime: number
    questionCount: number
    correctRate: number
  }[]
}

export interface ImportContentRequest {
  title: string
  text?: string
  tags?: string[]
  file_type?: string   // "text" | "pdf"
  file_content?: string // base64 encoded file
  pages?: string[]     // base64 images of PDF pages
}

export interface ImportContentResponse {
  id: string
  chunks: ContentChunk[]
}

export interface TrainingMode {
  value: 'fill_blank' | 'choice' | 'wrong_book' | 'voice'
  label: string
  description: string
  icon: string
  color: string
  tag: string
  tagType: 'success' | 'info' | 'warning' | 'danger'
}

export interface VoiceSelection {
  type: 'full' | 'chunk'
  content_id: string
  chunk_id?: string
  content: string
  title: string
}

export interface StartTrainingRequest {
  mode: 'fill_blank' | 'choice' | 'wrong_book' | 'voice'
  contentIds?: string[]
  chunkIds?: string[]
  questionCount?: number
  voiceSelections?: VoiceSelection[]
}

export interface SubmitAnswerRequest {
  sessionId: string
  questionId: string
  answer: string
}

export interface SubmitAnswerResponse {
  score: number
  feedback: string
  correct: boolean
  correctAnswer?: string
  // 后端返回的原始字段
  correct_answer?: string
  explanation?: string
  suggestions?: string[]
}

export interface QuestionGenerationProgress {
  taskId: string
  sessionId: string
  status: 'pending' | 'generating' | 'completed' | 'failed'
  progress: number
  totalCount: number
  generatedCount: number
  questions: TrainingQuestion[]
  errorMessage?: string
}

// ============== 记忆事件 ==============

export interface MemoryEvent {
  id: number
  userId: string
  eventType: string
  timestamp: string
  contentId?: string
  chunkId?: string
  sessionId?: string
  data: Record<string, any>
  memoryType: 'short_term' | 'long_term'
  weight: number
  consolidated: boolean
}

export interface MemoryEventListResponse {
  events: MemoryEvent[]
  totalCount: number
}

// ============== 知识掌握图谱 ==============

export interface KnowledgeMastery {
  chunkId: string
  contentId: string
  masteryLevel: number
  attemptCount: number
  correctCount: number
  avgScore: number
  bestScore: number
  lastReviewedAt?: string
  reviewStage: number
  retentionRate: number
  isWeakPoint: boolean
  isMastered: boolean
  chunkContent?: string
  contentTitle?: string
}

export interface KnowledgeMasteryListResponse {
  items: KnowledgeMastery[]
  totalCount: number
}

// ============== 薄弱知识点 ==============

export interface WeakPointDetail {
  chunkId: string
  contentId: string
  contentTitle?: string
  chunkContent?: string
  masteryLevel: number
  attemptCount: number
  correctCount: number
  avgScore: number
  isMastered: boolean
}

export interface WeakPointListResponse {
  items: WeakPointDetail[]
  totalCount: number
}

// ============== Anki 卡片 ==============

export interface AnkiCard {
  id: string
  userId: string
  chunkId: string
  contentId: string
  front: string
  back: string
  cardType: 'basic' | 'cloze'
  interval: number
  easiness: number
  repetitions: number
  dueAt: string | null
  createdAt: string
}

export interface AnkiCardListResponse {
  cards: AnkiCard[]
  totalCount: number
}

export interface AnkiReviewRequest {
  rating: 1 | 2 | 3 | 4
}

export interface AnkiReviewResponse {
  card: AnkiCard
  prevInterval: number
  newInterval: number
}

export interface AnkiDueCountResponse {
  count: number
}

// ============== 成就勋章墙 ==============

export type BadgeTier = 'none' | 'bronze' | 'silver' | 'gold' | 'diamond'

export interface BadgeTierDefinition {
  tier: BadgeTier
  threshold: number
  label: string
  description: string
}

export interface BadgeDefinition {
  id: string
  name: string
  icon: string
  description: string
  eventTypes: string[]
  gradientFrom: string
  gradientTo: string
  tiers: BadgeTierDefinition[]
}

export interface BadgeStatus {
  definition: BadgeDefinition
  currentTier: BadgeTier
  currentCount: number
  nextTier: BadgeTier | null
  progress: number
  latestEvents: MemoryEvent[]
}

export interface WeaknessItem {
  title: string
  description: string
  severity: 'low' | 'medium' | 'high'
  icon: string
  relatedEventType: string
  suggestion: string
  actionLabel: string
  actionRoute?: string
}
