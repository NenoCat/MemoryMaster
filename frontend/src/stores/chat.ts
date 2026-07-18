/**
 * Chat Store — 对话状态管理
 */
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import {
  sendMessage,
  getChatSessions,
  getChatHistory,
  deleteChatSession,
  createChatSession,
  type ChatMessageItem,
  type ChatSessionItem,
  type ActionData,
} from '@/api/chat'

export const useChatStore = defineStore('chat', () => {
  // ====== State ======
  const sessions = ref<ChatSessionItem[]>([])
  const currentSessionId = ref<string | null>(null)
  const messages = ref<ChatMessageItem[]>([])
  const loading = ref(false)
  const sendingMessage = ref(false)

  // ====== Computed ======
  const currentSession = computed(() =>
    sessions.value.find((s) => s.id === currentSessionId.value) ?? null
  )

  const hasActiveSession = computed(() => !!currentSessionId.value)

  // ====== Actions ======

  /** 加载会话列表 */
  async function fetchSessions() {
    try {
      const res = await getChatSessions()
      sessions.value = res.sessions
    } catch (e) {
      console.error('加载会话列表失败:', e)
    }
  }

  /** 新建会话 */
  async function newSession() {
    try {
      const res = await createChatSession()
      currentSessionId.value = res.session_id
      messages.value = []
      await fetchSessions()
    } catch (e) {
      console.error('新建会话失败:', e)
    }
  }

  /** 选择会话 */
  async function selectSession(sessionId: string) {
    currentSessionId.value = sessionId
    loading.value = true
    try {
      const res = await getChatHistory(sessionId)
      messages.value = res.messages
    } catch (e) {
      console.error('加载消息历史失败:', e)
    } finally {
      loading.value = false
    }
  }

  /** 发送消息 */
  async function send(message: string): Promise<ActionData | null> {
    if (!message.trim() || sendingMessage.value) return null

    sendingMessage.value = true
    // 乐观更新：先把用户消息显示出来
    const tempUserMsg: ChatMessageItem = {
      id: -Date.now(),
      session_id: currentSessionId.value || '',
      role: 'user',
      content: message,
      action_data: null,
      created_at: new Date().toISOString(),
    }
    messages.value.push(tempUserMsg)

    try {
      const res = await sendMessage({
        message,
        session_id: currentSessionId.value,
      })

      // 更新 session_id（首次发送时后端创建新会话）
      if (!currentSessionId.value) {
        currentSessionId.value = res.session_id
      }

      // 添加 AI 回复
      const assistantMsg: ChatMessageItem = {
        id: Date.now(),
        session_id: res.session_id,
        role: 'assistant',
        content: res.reply,
        action_data: res.action,
        created_at: new Date().toISOString(),
      }
      messages.value.push(assistantMsg)

      // 刷新会话列表
      await fetchSessions()

      return res.action
    } catch (e) {
      console.error('发送消息失败:', e)
      // 添加错误提示
      const errorMsg: ChatMessageItem = {
        id: Date.now() + 1,
        session_id: currentSessionId.value || '',
        role: 'assistant',
        content: '抱歉，消息发送失败，请稍后重试。',
        action_data: null,
        created_at: new Date().toISOString(),
      }
      messages.value.push(errorMsg)
      return null
    } finally {
      sendingMessage.value = false
    }
  }

  /** 删除会话 */
  async function removeSession(sessionId: string) {
    try {
      await deleteChatSession(sessionId)
      if (currentSessionId.value === sessionId) {
        currentSessionId.value = null
        messages.value = []
      }
      await fetchSessions()
    } catch (e) {
      console.error('删除会话失败:', e)
    }
  }

  /** 清空当前对话 */
  function clearCurrent() {
    currentSessionId.value = null
    messages.value = []
  }

  return {
    sessions,
    currentSessionId,
    messages,
    loading,
    sendingMessage,
    currentSession,
    hasActiveSession,
    fetchSessions,
    newSession,
    selectSession,
    send,
    removeSession,
    clearCurrent,
  }
})
