import apiClient from './client'
import type { ReviewItem } from '@/types'

interface ReviewListResponse {
  user_id: string
  items: Array<{
    chunk_id: string
    content_id: string
    content_preview: string
    content_full: string
    keywords: string[]
    review_stage: number
    next_review_date: string
    priority: 'high' | 'medium' | 'low'
  }>
  total_count: number
}

export const memoryApi = {
  getReviewList: async (): Promise<ReviewItem[]> => {
    const response = await apiClient.get<ReviewListResponse>('/memory/reviews')
    return response.items.map(item => ({
      chunkId: item.chunk_id,
      content: item.content_preview,
      contentFull: item.content_full || item.content_preview,
      keywords: item.keywords || [],
      nextReviewAt: item.next_review_date,
      reviewCount: item.review_stage,
      retentionRate: item.priority === 'high' ? 0.3 : item.priority === 'medium' ? 0.6 : 0.9,
    }))
  },

  scheduleReview: (chunkId: string, performance: 'good' | 'medium' | 'bad'): Promise<void> => {
    const scoreMap = { good: 90, medium: 70, bad: 50 }
    return apiClient.post('/memory/schedule', {
      chunk_id: chunkId,
      performance_score: scoreMap[performance],
    })
  },
}
