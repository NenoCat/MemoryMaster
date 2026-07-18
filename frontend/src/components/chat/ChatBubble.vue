<template>
  <div :class="['chat-bubble', message.role]">
    <!-- 头像 -->
    <div class="bubble-avatar">
      <el-avatar v-if="message.role === 'assistant'" :size="32" class="avatar-ai">
        🤖
      </el-avatar>
      <el-avatar v-else :size="32" class="avatar-user">
        😊
      </el-avatar>
    </div>
    <!-- 内容 -->
    <div class="bubble-body">
      <div class="bubble-name">
        {{ message.role === 'assistant' ? '小侠' : '我' }}
      </div>
      <div class="bubble-content">
        <p v-html="formattedContent"></p>
        <!-- 动作按钮 -->
        <div v-if="message.action_data && message.action_data.type !== 'none'" class="bubble-action">
          <el-button
            v-if="message.action_data.type === 'start_training'"
            type="primary"
            size="small"
            @click="handleAction"
          >
            <el-icon><VideoPlay /></el-icon>
            开始训练
          </el-button>
          <el-button
            v-if="message.action_data.type === 'start_review'"
            type="success"
            size="small"
            @click="handleAction"
          >
            <el-icon><Timer /></el-icon>
            开始复习
          </el-button>
          <el-button
            v-if="message.action_data.type === 'navigate'"
            size="small"
            @click="handleAction"
          >
            <el-icon><Right /></el-icon>
            前往查看
          </el-button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { VideoPlay, Timer, Right } from '@element-plus/icons-vue'
import type { ChatMessageItem } from '@/api/chat'

const props = defineProps<{
  message: ChatMessageItem
}>()

const emit = defineEmits<{
  (e: 'action', action: ChatMessageItem['action_data']): void
}>()

const router = useRouter()

const formattedContent = computed(() => {
  // 简单换行处理
  return props.message.content
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/\n/g, '<br>')
})

function handleAction() {
  const action = props.message.action_data
  if (!action) return

  if (action.type === 'start_training') {
    router.push({
      path: '/training',
      query: {
        contentIds: action.params.content_ids?.join(','),
        mode: action.params.mode || 'fill_blank',
        count: action.params.question_count || 5,
      },
    })
  } else if (action.type === 'start_review') {
    router.push({
      path: '/review',
      query: {
        contentIds: action.params.content_ids?.join(','),
      },
    })
  } else if (action.type === 'navigate') {
    const route = action.params.route || '/'
    router.push(route)
  }

  emit('action', action)
}
</script>

<style scoped>
.chat-bubble {
  display: flex;
  gap: 10px;
  margin-bottom: 16px;
  max-width: 85%;
}

.chat-bubble.user {
  flex-direction: row-reverse;
  margin-left: auto;
}

.chat-bubble.assistant {
  margin-right: auto;
}

.bubble-avatar {
  flex-shrink: 0;
}

.avatar-ai {
  background: linear-gradient(135deg, #4ECDC4, #44A08D);
}

.avatar-user {
  background: linear-gradient(135deg, #FF6B6B, #FF8E53);
}

.bubble-body {
  max-width: calc(100% - 50px);
}

.bubble-name {
  font-size: 12px;
  color: #909399;
  margin-bottom: 4px;
}

.chat-bubble.user .bubble-name {
  text-align: right;
}

.bubble-content {
  padding: 10px 14px;
  border-radius: 12px;
  line-height: 1.6;
  font-size: 14px;
  word-break: break-word;
}

.chat-bubble.assistant .bubble-content {
  background: #fff;
  border: 1px solid #e4e7ed;
  border-top-left-radius: 4px;
  color: #303133;
}

.chat-bubble.user .bubble-content {
  background: linear-gradient(135deg, #4ECDC4, #44A08D);
  color: #fff;
  border-top-right-radius: 4px;
}

.bubble-content p {
  margin: 0;
}

.bubble-action {
  margin-top: 10px;
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.bubble-action .el-button {
  border-radius: 16px;
}
</style>
