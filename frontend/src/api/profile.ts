import apiClient from './client'
import type { UserProfile, LearningStats, MemoryEventListResponse, KnowledgeMasteryListResponse, WeakPointListResponse } from '@/types'

interface BackendProfile {
  user_id: string
  learning_style: string
  memory_speed: string
  memory_retention: string
  learning_stability: string
  progress_trend: string
  weak_points: string[]
  strengths: string[]
}

interface BackendStats {
  total_study_time: number
  total_questions: number
  correct_rate: number
  streak_days: number
  last_study_date: string | null
}

export interface ChartDataPoint {
  date: string
  week_label?: string
  question_count: number
  correct_count: number
  correct_rate: number
  avg_score: number
}

export interface ChartStatsResponse {
  period: 'daily' | 'weekly'
  data: ChartDataPoint[]
}

interface BackendMemoryEvent {
  id: number
  user_id: string
  event_type: string
  timestamp: string
  content_id?: string
  chunk_id?: string
  session_id?: string
  data: Record<string, any>
  memory_type: 'short_term' | 'long_term'
  weight: number
  consolidated: boolean
}

interface BackendMemoryEventListResponse {
  events: BackendMemoryEvent[]
  total_count: number
}

interface BackendKnowledgeMastery {
  chunk_id: string
  content_id: string
  mastery_level: number
  attempt_count: number
  correct_count: number
  avg_score: number
  best_score: number
  last_reviewed_at?: string
  review_stage: number
  retention_rate: number
  is_weak_point: boolean
  is_mastered: boolean
  chunk_content?: string
  content_title?: string
}

interface BackendKnowledgeMasteryListResponse {
  items: BackendKnowledgeMastery[]
  total_count: number
}

interface BackendWeakPointDetail {
  chunk_id: string
  content_id: string
  content_title?: string
  chunk_content?: string
  mastery_level: number
  attempt_count: number
  correct_count: number
  avg_score: number
  is_mastered: boolean
}

interface BackendWeakPointListResponse {
  items: BackendWeakPointDetail[]
  total_count: number
}

export const profileApi = {
  getProfile: async (): Promise<UserProfile> => {
    const [profileData, statsData] = await Promise.all([
      apiClient.get<BackendProfile>('/profile/me'),
      apiClient.get<BackendStats>('/profile/me/stats').catch(() => ({ total_study_time: 0, total_questions: 0, correct_rate: 0, streak_days: 0, last_study_date: null }))
    ])
    return {
      userId: profileData.user_id,
      learningStyle: profileData.learning_style as UserProfile['learningStyle'],
      memorySpeed: profileData.memory_speed as UserProfile['memorySpeed'],
      memoryRetention: profileData.memory_retention as UserProfile['memoryRetention'],
      stability: profileData.learning_stability as UserProfile['stability'],
      trend: profileData.progress_trend as UserProfile['trend'],
      weakPoints: profileData.weak_points,
      strengths: profileData.strengths || [],
      totalStudyTime: statsData.total_study_time,
      totalQuestions: statsData.total_questions,
      averageScore: Math.round(statsData.correct_rate),
    }
  },

  getStats: async (): Promise<LearningStats> => {
    const data = await apiClient.get<BackendStats>('/profile/me/stats')
    const today = new Date().toISOString().split('T')[0]
    return {
      dailyStats: [
        {
          date: today,
          studyTime: data.total_study_time,
          questionCount: data.total_questions,
          correctRate: data.correct_rate,
        },
      ],
      weeklyStats: [],
    }
  },

  getChartStats: async (period: 'daily' | 'weekly' = 'daily'): Promise<ChartStatsResponse> => {
    return apiClient.get<ChartStatsResponse>(`/profile/me/chart-stats?period=${period}`)
  },

  getMemoryEvents: async (params?: {
    memory_type?: string
    event_type?: string
    limit?: number
  }): Promise<MemoryEventListResponse> => {
    const query = new URLSearchParams()
    if (params?.memory_type) query.set('memory_type', params.memory_type)
    if (params?.event_type) query.set('event_type', params.event_type)
    if (params?.limit) query.set('limit', String(params.limit))
    const qs = query.toString()
    const data = await apiClient.get<BackendMemoryEventListResponse>(
      `/profile/me/memory-events${qs ? '?' + qs : ''}`
    )
    return {
      events: data.events.map((e) => ({
        id: e.id,
        userId: e.user_id,
        eventType: e.event_type,
        timestamp: e.timestamp,
        contentId: e.content_id,
        chunkId: e.chunk_id,
        sessionId: e.session_id,
        data: e.data,
        memoryType: e.memory_type,
        weight: e.weight,
        consolidated: e.consolidated,
      })),
      totalCount: data.total_count,
    }
  },

  getKnowledgeMastery: async (): Promise<KnowledgeMasteryListResponse> => {
    const data = await apiClient.get<BackendKnowledgeMasteryListResponse>(
      '/profile/me/knowledge-mastery'
    )
    return {
      items: data.items.map((m) => ({
        chunkId: m.chunk_id,
        contentId: m.content_id,
        masteryLevel: m.mastery_level,
        attemptCount: m.attempt_count,
        correctCount: m.correct_count,
        avgScore: m.avg_score,
        bestScore: m.best_score,
        lastReviewedAt: m.last_reviewed_at,
        reviewStage: m.review_stage,
        retentionRate: m.retention_rate,
        isWeakPoint: m.is_weak_point,
        isMastered: m.is_mastered,
        chunkContent: m.chunk_content,
        contentTitle: m.content_title,
      })),
      totalCount: data.total_count,
    }
  },

  getWeakPoints: async (): Promise<WeakPointListResponse> => {
    const data = await apiClient.get<BackendWeakPointListResponse>(
      '/profile/me/weak-points'
    )
    return {
      items: data.items.map((w) => ({
        chunkId: w.chunk_id,
        contentId: w.content_id,
        contentTitle: w.content_title,
        chunkContent: w.chunk_content,
        masteryLevel: w.mastery_level,
        attemptCount: w.attempt_count,
        correctCount: w.correct_count,
        avgScore: w.avg_score,
        isMastered: w.is_mastered,
      })),
      totalCount: data.total_count,
    }
  },
}
