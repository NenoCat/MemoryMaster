import apiClient from './client'
import type { ContentItem, ImportContentRequest, ImportContentResponse } from '@/types'

// 转换后端 snake_case 到前端 camelCase
const convertContent = (data: any): ContentItem => {
  return {
    ...data,
    createdAt: data.created_at || data.createdAt,
    updatedAt: data.updated_at || data.updatedAt,
    chunks: (data.chunks || []).map((chunk: any) => ({
      ...chunk,
      createdAt: chunk.created_at || chunk.createdAt,
    })),
  }
}

export interface SimilarChunk {
  chunkId: string
  contentId: string
  content: string
  keywords: string[]
  tags: string[]
  difficulty: 'easy' | 'medium' | 'hard'
  similarity: number
}

export interface SearchResult {
  chunkId: string
  contentId: string
  content: string
  title: string
  keywords: string[]
  tags: string[]
  difficulty: 'easy' | 'medium' | 'hard'
  similarity: number
}

export const contentApi = {
  importContent: async (data: ImportContentRequest): Promise<ImportContentResponse> => {
    const result = await apiClient.post('/content/import', data, { timeout: 0 }) as any
    return {
      id: result.content_id || result.id,
      chunks: (result.chunks || []).map((chunk: any) => ({
        ...chunk,
        createdAt: chunk.created_at || chunk.createdAt,
      })),
    }
  },

  getContentList: async (): Promise<ContentItem[]> => {
    const data = await apiClient.get('/content') as any
    return (data || []).map(convertContent)
  },

  getContent: async (id: string): Promise<ContentItem> => {
    const data = await apiClient.get(`/content/${id}`) as any
    return convertContent(data)
  },

  deleteContent: (id: string): Promise<void> => {
    return apiClient.delete(`/content/${id}`)
  },

  updateContent: async (id: string, data: Partial<ContentItem> & { text?: string; file_type?: string; file_content?: string; pages?: string[] }): Promise<ContentItem> => {
    const result = await apiClient.put(`/content/${id}`, data) as any
    return convertContent(result)
  },

  getSimilarContent: async (id: string): Promise<SimilarChunk[]> => {
    const result = await apiClient.get(`/content/${id}/similar`) as any
    const chunks = result.similar_chunks || []
    return chunks.map((item: any) => ({
      chunkId: item.chunk_id || item.chunkId,
      contentId: item.content_id || item.contentId,
      content: item.content,
      keywords: item.keywords || [],
      tags: item.tags || [],
      difficulty: item.difficulty || 'medium',
      similarity: item.similarity || 0,
    }))
  },

  searchContent: async (query: string, topK: number = 10): Promise<SearchResult[]> => {
    const result = await apiClient.get('/content/search', { params: { q: query, top_k: topK } }) as any
    const results = result.results || []
    return results.map((item: any) => ({
      chunkId: item.chunk_id || item.chunkId,
      contentId: item.content_id || item.contentId,
      content: item.content,
      title: item.title || '',
      keywords: item.keywords || [],
      tags: item.tags || [],
      difficulty: item.difficulty || 'medium',
      similarity: item.similarity || 0,
    }))
  },
}
