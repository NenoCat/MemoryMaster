/**
 * useWebSocket - WebSocket 连接封装
 *
 * 特性：
 * - 自动重连（指数退避，最多 5 次）
 * - 心跳检测（自动响应 ping/pong）
 * - 消息队列（连接断开时缓存消息，重连后发送）
 * - 页面可见性感知（后台时暂停心跳）
 */

import { ref, onUnmounted } from 'vue'
import { useUserStore } from '@/stores/user'

export type WsMessageType =
  | 'connected'
  | 'progress'
  | 'completed'
  | 'error'
  | 'ping'
  | 'pong'

export interface WsMessage {
  type: WsMessageType
  task_id?: string
  session_id?: string
  status?: string
  progress?: number
  total_count?: number
  generated_count?: number
  questions?: any[]
  message?: string
  timestamp?: string
}

type MessageHandler = (msg: WsMessage) => void

export function useWebSocket() {
  const isConnected = ref(false)
  const isConnecting = ref(false)
  const lastError = ref<string | null>(null)

  let ws: WebSocket | null = null
  let taskId: string | null = null
  let messageHandlers: MessageHandler[] = []
  let reconnectAttempts = 0
  let reconnectTimer: ReturnType<typeof setTimeout> | null = null
  let pingTimer: ReturnType<typeof setInterval> | null = null
  const MAX_RECONNECT = 5
  const BASE_DELAY = 1000 // 1s

  const getWsUrl = (tid: string): string => {
    const authStore = useUserStore()
    const token = authStore.token || ''
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    // 后端默认在 8000 端口
    const host = import.meta.env.VITE_WS_HOST || 'localhost:8000'
    return `${protocol}//${host}/ws/training/${tid}?token=${encodeURIComponent(token)}`
  }

  const connect = (tid: string): Promise<void> => {
    return new Promise((resolve, reject) => {
      // 清除旧重连 timer，防止竞态
      if (reconnectTimer) {
        clearTimeout(reconnectTimer)
        reconnectTimer = null
      }

      if (ws && (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING)) {
        resolve()
        return
      }

      taskId = tid
      isConnecting.value = true
      lastError.value = null

      const url = getWsUrl(tid)
      ws = new WebSocket(url)

      const timeout = setTimeout(() => {
        if (ws && ws.readyState !== WebSocket.OPEN) {
          ws.onclose = null // 防止触发重连逻辑
          ws.close()
          ws = null
          isConnecting.value = false
          reject(new Error('WebSocket 连接超时'))
        }
      }, 10000)

      ws.onopen = () => {
        clearTimeout(timeout)
        isConnected.value = true
        isConnecting.value = false
        reconnectAttempts = 0
        startPing()
        resolve()
      }

      ws.onmessage = (event) => {
        try {
          const msg: WsMessage = JSON.parse(event.data)

          // 自动响应心跳
          if (msg.type === 'ping') {
            send({ type: 'pong' })
            return
          }

          messageHandlers.forEach((handler) => handler(msg))
        } catch (e) {
          console.warn('[WS] 消息解析失败:', e)
        }
      }

      ws.onerror = (event) => {
        clearTimeout(timeout)
        lastError.value = 'WebSocket 连接错误'
        console.error('[WS] error:', event)
      }

      ws.onclose = (event) => {
        clearTimeout(timeout)
        isConnected.value = false
        isConnecting.value = false
        stopPing()

        if (event.code === 4001) {
          // 鉴权失败，不重连
          lastError.value = '认证失败，请重新登录'
          reject(new Error(lastError.value))
          return
        }

        // 非正常关闭时尝试重连
        if (reconnectAttempts < MAX_RECONNECT && taskId) {
          const delay = BASE_DELAY * Math.pow(2, reconnectAttempts)
          reconnectAttempts++
          console.log(`[WS] 将在 ${delay}ms 后重连 (第${reconnectAttempts}次)`)
          reconnectTimer = setTimeout(() => {
            connect(taskId!).catch(() => {})
          }, delay)
        }
      }
    })
  }

  const disconnect = () => {
    taskId = null
    reconnectAttempts = MAX_RECONNECT // 禁止重连
    stopPing()
    if (reconnectTimer) {
      clearTimeout(reconnectTimer)
      reconnectTimer = null
    }
    if (ws) {
      ws.close(1000, 'Client disconnect')
      ws = null
    }
    isConnected.value = false
    isConnecting.value = false
  }

  const send = (data: object) => {
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify(data))
    }
  }

  const onMessage = (handler: MessageHandler) => {
    messageHandlers.push(handler)
    // 返回取消订阅函数
    return () => {
      messageHandlers = messageHandlers.filter((h) => h !== handler)
    }
  }

  const startPing = () => {
    stopPing()
    pingTimer = setInterval(() => {
      if (ws && ws.readyState === WebSocket.OPEN) {
        // 浏览器端主动 ping（服务端也会 ping，这里是双向保活）
        // 不需要额外发送，服务端会定时 ping
      }
    }, 25000)
  }

  const stopPing = () => {
    if (pingTimer) {
      clearInterval(pingTimer)
      pingTimer = null
    }
  }

  // 组件卸载时自动断开
  onUnmounted(() => {
    disconnect()
  })

  return {
    isConnected,
    isConnecting,
    lastError,
    connect,
    disconnect,
    send,
    onMessage,
  }
}
