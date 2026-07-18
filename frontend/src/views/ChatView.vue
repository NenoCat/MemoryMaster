<template>
  <div class="chat-view">
    <!-- 左侧：会话列表 -->
    <div class="chat-sidebar">
      <div class="sidebar-header">
        <el-button type="primary" @click="handleNewSession" :icon="Plus" round size="small">
          新对话
        </el-button>
      </div>
      <div class="session-list">
        <div
          v-for="session in chatStore.sessions"
          :key="session.id"
          :class="['session-item', { active: session.id === chatStore.currentSessionId }]"
          @click="chatStore.selectSession(session.id)"
        >
          <el-icon><ChatDotRound /></el-icon>
          <span class="session-title">{{ session.title || '新对话' }}</span>
          <el-button
            class="session-delete"
            :icon="Delete"
            size="small"
            text
            @click.stop="chatStore.removeSession(session.id)"
          />
        </div>
        <div v-if="chatStore.sessions.length === 0" class="empty-sessions">
          <el-icon size="40" color="#C0C4CC"><ChatDotRound /></el-icon>
          <p>暂无对话</p>
          <p class="hint">点击上方按钮开始新对话</p>
        </div>
      </div>
    </div>

    <!-- 右侧：对话区域 -->
    <div class="chat-main">
      <!-- 欢迎页面（无会话时） -->
      <div v-if="!chatStore.hasActiveSession && chatStore.messages.length === 0" class="chat-welcome">
        <div class="welcome-icon">🤖</div>
        <h2>你好，我是小侠！</h2>
        <p>你的智能学习助手，试试对我说：</p>
        <div class="quick-prompts">
          <el-button
            v-for="prompt in quickPrompts"
            :key="prompt.text"
            round
            @click="handleQuickPrompt(prompt.text)"
          >
            {{ prompt.emoji }} {{ prompt.text }}
          </el-button>
        </div>
      </div>

      <!-- 消息列表 -->
      <div v-else class="chat-messages" ref="messagesContainer">
        <ChatBubble
          v-for="msg in chatStore.messages"
          :key="msg.id"
          :message="msg"
          @action="handleAction"
        />
        <!-- 加载中指示器 -->
        <div v-if="chatStore.sendingMessage" class="typing-indicator">
          <el-avatar :size="32" class="avatar-ai">🤖</el-avatar>
          <div class="typing-dots">
            <span></span><span></span><span></span>
          </div>
        </div>
      </div>

      <!-- 输入框 -->
      <div class="chat-input">
        <el-input
          v-model="inputText"
          placeholder="输入消息，如：帮我安排今天的复习..."
          @keyup.enter="handleSend"
          :disabled="chatStore.sendingMessage"
          clearable
          size="large"
        >
          <template #append>
            <el-button
              :icon="Promotion"
              @click="handleSend"
              :loading="chatStore.sendingMessage"
              type="primary"
            />
          </template>
        </el-input>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, nextTick, onMounted, watch } from 'vue'
import { Plus, Delete, ChatDotRound, Promotion } from '@element-plus/icons-vue'
import { useChatStore } from '@/stores/chat'
import ChatBubble from '@/components/chat/ChatBubble.vue'

const chatStore = useChatStore()
const inputText = ref('')
const messagesContainer = ref<HTMLElement | null>(null)

const quickPrompts = [
  { emoji: '📖', text: '帮我安排今天的复习' },
  { emoji: '✏️', text: '我想做历史相关的训练' },
  { emoji: '📊', text: '查看我的学习进度' },
  { emoji: '📚', text: '有什么历史相关的内容？' },
]

onMounted(() => {
  chatStore.fetchSessions()
})

// 自动滚动到底部
watch(
  () => chatStore.messages.length,
  async () => {
    await nextTick()
    scrollToBottom()
  }
)

watch(
  () => chatStore.sendingMessage,
  async (val) => {
    if (val) {
      await nextTick()
      scrollToBottom()
    }
  }
)

function scrollToBottom() {
  if (messagesContainer.value) {
    messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
  }
}

async function handleSend() {
  const text = inputText.value.trim()
  if (!text) return
  inputText.value = ''
  await chatStore.send(text)
}

async function handleQuickPrompt(text: string) {
  inputText.value = ''
  await chatStore.send(text)
}

async function handleNewSession() {
  await chatStore.newSession()
}

function handleAction(_action: unknown) {
  // 动作已在 ChatBubble 组件内部处理（路由跳转）
  inputText.value = ''
}
</script>

<style scoped>
.chat-view {
  display: flex;
  height: calc(100vh - 100px);
  background: #fff;
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.06);
}

/* ===== 侧栏 ===== */
.chat-sidebar {
  width: 220px;
  border-right: 1px solid #e4e7ed;
  display: flex;
  flex-direction: column;
  background: #f9fafb;
}

.sidebar-header {
  padding: 16px;
  border-bottom: 1px solid #e4e7ed;
  text-align: center;
}

.session-list {
  flex: 1;
  overflow-y: auto;
  padding: 8px;
}

.session-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.2s;
  margin-bottom: 4px;
}

.session-item:hover {
  background: #ecf5ff;
}

.session-item.active {
  background: #d9ecff;
  color: #409eff;
}

.session-title {
  flex: 1;
  font-size: 13px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.session-delete {
  opacity: 0;
  transition: opacity 0.2s;
}

.session-item:hover .session-delete {
  opacity: 1;
}

.empty-sessions {
  text-align: center;
  padding: 40px 16px;
  color: #909399;
}

.empty-sessions p {
  margin: 8px 0 0;
  font-size: 13px;
}

.empty-sessions .hint {
  font-size: 12px;
  color: #c0c4cc;
}

/* ===== 主区域 ===== */
.chat-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
}

/* 欢迎页 */
.chat-welcome {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #606266;
}

.welcome-icon {
  font-size: 64px;
  margin-bottom: 16px;
}

.chat-welcome h2 {
  font-size: 22px;
  margin: 0 0 8px;
  color: #303133;
}

.chat-welcome p {
  font-size: 14px;
  color: #909399;
  margin: 0 0 20px;
}

.quick-prompts {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  justify-content: center;
  max-width: 500px;
}

.quick-prompts .el-button {
  border-radius: 20px;
}

/* 消息列表 */
.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 20px 24px;
  background: linear-gradient(135deg, #f5f7fa 0%, #fafbfc 100%);
}

/* 输入中指示器 */
.typing-indicator {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 8px;
}

.avatar-ai {
  background: linear-gradient(135deg, #4ECDC4, #44A08D);
}

.typing-dots {
  display: flex;
  gap: 4px;
  padding: 8px 12px;
  background: #fff;
  border-radius: 12px;
  border-top-left-radius: 4px;
  border: 1px solid #e4e7ed;
}

.typing-dots span {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #c0c4cc;
  animation: typing-bounce 1.4s infinite ease-in-out;
}

.typing-dots span:nth-child(1) { animation-delay: 0s; }
.typing-dots span:nth-child(2) { animation-delay: 0.2s; }
.typing-dots span:nth-child(3) { animation-delay: 0.4s; }

@keyframes typing-bounce {
  0%, 80%, 100% { transform: scale(0.6); opacity: 0.4; }
  40% { transform: scale(1); opacity: 1; }
}

/* 输入框 */
.chat-input {
  padding: 16px 24px;
  border-top: 1px solid #e4e7ed;
  background: #fff;
}

.chat-input :deep(.el-input-group__append) {
  padding: 0;
}

.chat-input :deep(.el-input-group__append .el-button) {
  border-radius: 0 8px 8px 0;
}
</style>
