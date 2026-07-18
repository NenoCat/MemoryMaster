import apiClient from './client'
import type { AnkiCardListResponse, AnkiReviewResponse, AnkiDueCountResponse } from '@/types'

const convertCard = (data: any) => ({
  id: data.id,
  userId: data.user_id || data.userId,
  chunkId: data.chunk_id || data.chunkId,
  contentId: data.content_id || data.contentId,
  front: data.front,
  back: data.back,
  cardType: data.card_type || data.cardType || 'basic',
  interval: data.interval,
  easiness: data.easiness,
  repetitions: data.repetitions,
  dueAt: data.due_at || data.dueAt,
  createdAt: data.created_at || data.createdAt,
})

export const ankiApi = {
  generateCards: async (chunkId: string): Promise<AnkiCardListResponse> => {
    const result = await apiClient.post(`/anki/cards/${chunkId}`) as any
    return {
      cards: (result.cards || []).map(convertCard),
      totalCount: result.total_count || result.totalCount || 0,
    }
  },

  createCardManual: async (chunkId: string, front: string, back: string, cardType: 'basic' | 'cloze' = 'basic') => {
    const result = await apiClient.post(`/anki/cards/${chunkId}/manual`, {
      front, back, card_type: cardType,
    }) as any
    return convertCard(result)
  },

  getChunkCards: async (chunkId: string): Promise<AnkiCardListResponse> => {
    const result = await apiClient.get(`/anki/cards/${chunkId}`) as any
    return {
      cards: (result.cards || []).map(convertCard),
      totalCount: result.total_count || result.totalCount || 0,
    }
  },

  getDueCards: async (): Promise<AnkiCardListResponse> => {
    const result = await apiClient.get('/anki/due-cards') as any
    return {
      cards: (result.cards || []).map(convertCard),
      totalCount: result.total_count || result.totalCount || 0,
    }
  },

  getDueCount: async (): Promise<AnkiDueCountResponse> => {
    const result = await apiClient.get('/anki/due-count') as any
    return { count: result.count || 0 }
  },

  submitReview: async (cardId: string, rating: 1 | 2 | 3 | 4): Promise<AnkiReviewResponse> => {
    const result = await apiClient.post(`/anki/cards/${cardId}/review`, { rating }) as any
    return {
      card: convertCard(result.card),
      prevInterval: result.prev_interval ?? result.prevInterval ?? 0,
      newInterval: result.new_interval ?? result.newInterval ?? 0,
    }
  },

  deleteCard: async (cardId: string): Promise<void> => {
    await apiClient.delete(`/anki/cards/${cardId}`)
  },
}
