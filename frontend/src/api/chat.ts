/**
 * Chat API — 自然语言对话接口
 */
import apiClient from './client'

export interface ActionData {
  type: 'start_training' | 'start_review' | 'navigate' | 'none'
  params: Record<string, any>
}

export interface ChatRequest {
  message: string
  session_id?: string | null
}

export interface ChatResponse {
  session_id: string
  reply: string
  action: ActionData | null
}

export interface ChatMessageItem {
  id: number
  session_id: string
  role: 'user' | 'assistant'
  content: string
  action_data: ActionData | null
  created_at: string
}

export interface ChatSessionItem {
  id: string
  title: string | null
  created_at: string
  updated_at: string
}

export interface ChatHistoryResponse {
  session_id: string
  messages: ChatMessageItem[]
  total_count: number
}

export interface ChatSessionListResponse {
  sessions: ChatSessionItem[]
  total_count: number
}

/** 发送消息 */
export function sendMessage(data: ChatRequest): Promise<ChatResponse> {
  return apiClient.post<ChatResponse>('/chat', data)
}

/** 获取会话列表 */
export function getChatSessions(): Promise<ChatSessionListResponse> {
  return apiClient.get<ChatSessionListResponse>('/chat/sessions')
}

/** 获取会话历史 */
export function getChatHistory(sessionId: string): Promise<ChatHistoryResponse> {
  return apiClient.get<ChatHistoryResponse>(`/chat/history/${sessionId}`)
}

/** 删除会话 */
export function deleteChatSession(sessionId: string): Promise<{ success: boolean }> {
  return apiClient.delete(`/chat/sessions/${sessionId}`)
}

/** 新建空会话 */
export function createChatSession(): Promise<{ session_id: string }> {
  return apiClient.post('/chat/sessions/new')
}
