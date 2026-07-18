<template>
  <div class="review-session">
    <div v-if="!sessionActive" class="session-start">
      <div class="start-icon">
        <el-icon :size="64" color="#409EFF"><Reading /></el-icon>
      </div>
      <h2 class="start-title">今日复习</h2>
      <p class="start-desc">
        共 <strong>{{ pendingCount }}</strong> 个内容块等待复习
      </p>
      <p class="start-hint">
        复习模式：先看提示，主动回忆内容，再翻转核对答案
      </p>
      <el-button
        type="primary"
        size="large"
        :disabled="pendingCount === 0"
        @click="$emit('start')"
      >
        开始复习
      </el-button>
    </div>

    <div v-else-if="currentItem" class="session-active">
      <div class="session-header">
        <el-progress
          :percentage="progress"
          :stroke-width="8"
          :format="() => `${completed + 1}/${total}`"
        />
        <el-button text @click="$emit('exit')">
          <el-icon><Close /></el-icon>
          退出复习
        </el-button>
      </div>

      <div class="flashcard-container" @click="handleFlip">
        <div class="flashcard" :class="{ 'is-flipped': isFlipped }">
          <div class="flashcard-front">
            <div class="card-badge">
              <el-tag size="small" type="warning">
                第 {{ currentItem.reviewCount + 1 }} 次复习
              </el-tag>
              <el-tag
                size="small"
                :type="retentionTagType"
                style="margin-left: 8px"
              >
                记忆保持率 {{ Math.round(currentItem.retentionRate * 100) }}%
              </el-tag>
            </div>

            <div class="hint-section">
              <p class="hint-label">试着回忆以下内容：</p>
              <div v-if="currentItem.keywords.length > 0" class="keyword-hints">
                <el-tag
                  v-for="kw in currentItem.keywords"
                  :key="kw"
                  size="default"
                  effect="plain"
                  class="keyword-tag"
                >
                  {{ kw }}
                </el-tag>
              </div>
              <p v-else class="text-hint">{{ textHint }}</p>
            </div>

            <p class="flip-hint">
              <el-icon><View /></el-icon>
              点击翻转查看完整内容
            </p>
          </div>

          <div class="flashcard-back">
            <div class="card-badge">
              <el-tag size="small" type="success">完整内容</el-tag>
            </div>
            <p class="full-content">{{ currentItem.contentFull }}</p>
          </div>
        </div>
      </div>

      <transition name="el-fade-in">
        <div v-if="isFlipped" class="rating-area">
          <p class="rating-label">你回忆得怎么样？</p>
          <div class="rating-buttons">
            <el-button
              type="danger"
              size="large"
              :loading="submitting"
              @click.stop="handleRate('bad')"
            >
              <span class="rating-text">想不起来</span>
              <span class="rating-sub">间隔缩短</span>
            </el-button>
            <el-button
              type="warning"
              size="large"
              :loading="submitting"
              @click.stop="handleRate('medium')"
            >
              <span class="rating-text">有些印象</span>
              <span class="rating-sub">按计划复习</span>
            </el-button>
            <el-button
              type="success"
              size="large"
              :loading="submitting"
              @click.stop="handleRate('good')"
            >
              <span class="rating-text">记忆清晰</span>
              <span class="rating-sub">间隔延长</span>
            </el-button>
          </div>
        </div>
      </transition>
    </div>

    <div v-else class="session-complete">
      <el-result icon="success" title="复习完成！" :sub-title="`你已复习 ${completed} 个内容块`">
        <template #extra>
          <el-button type="primary" @click="$emit('exit')">返回</el-button>
        </template>
      </el-result>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import type { ReviewItem } from '@/types'

const props = defineProps<{
  sessionActive: boolean
  currentItem: ReviewItem | null
  completed: number
  total: number
  progress: number
  pendingCount: number
}>()

const emit = defineEmits<{
  start: []
  rate: [performance: 'good' | 'medium' | 'bad']
  exit: []
}>()

const isFlipped = ref(false)
const submitting = ref(false)

const retentionTagType = computed(() => {
  if (!props.currentItem) return 'info'
  if (props.currentItem.retentionRate >= 0.8) return 'success'
  if (props.currentItem.retentionRate >= 0.5) return 'warning'
  return 'danger'
})

const textHint = computed(() => {
  if (!props.currentItem) return ''
  const text = props.currentItem.contentFull
  if (!text) return props.currentItem.content
  const firstSentence = text.split(/[。！？；]/)[0]
  if (firstSentence.length > 30) {
    return firstSentence.slice(0, 30) + '……'
  }
  return firstSentence || text.slice(0, 30)
})

const handleFlip = () => {
  if (!isFlipped.value) {
    isFlipped.value = true
  }
}

const handleRate = async (performance: 'good' | 'medium' | 'bad') => {
  submitting.value = true
  try {
    emit('rate', performance)
    isFlipped.value = false
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
.review-session {
  min-height: 400px;
}

.session-start {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 20px;
  text-align: center;
}

.start-icon {
  margin-bottom: 20px;
}

.start-title {
  font-size: 24px;
  font-weight: 600;
  color: #303133;
  margin: 0 0 12px 0;
}

.start-desc {
  font-size: 16px;
  color: #606266;
  margin: 0 0 8px 0;
}

.start-hint {
  font-size: 14px;
  color: #909399;
  margin: 0 0 24px 0;
}

.session-active {
  padding: 20px 0;
}

.session-header {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 20px;
}

.session-header .el-progress {
  flex: 1;
}

.flashcard-container {
  perspective: 1000px;
  cursor: pointer;
  margin: 0 auto;
  max-width: 560px;
}

.flashcard {
  position: relative;
  min-height: 260px;
  transition: transform 0.6s;
  transform-style: preserve-3d;
}

.flashcard.is-flipped {
  transform: rotateY(180deg);
}

.flashcard-front,
.flashcard-back {
  backface-visibility: hidden;
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  min-height: 260px;
  border-radius: 12px;
  padding: 24px;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  box-sizing: border-box;
}

.flashcard-front {
  background: linear-gradient(135deg, #fef0e8, #fde2c8);
  border: 1px solid #f5c6a0;
}

.flashcard-back {
  background: linear-gradient(135deg, #e8f8e8, #d5f0d5);
  border: 1px solid #a3d9a3;
  transform: rotateY(180deg);
}

.card-badge {
  position: absolute;
  top: 12px;
  left: 12px;
  display: flex;
  align-items: center;
}

.hint-section {
  text-align: center;
  padding: 10px 0;
}

.hint-label {
  font-size: 14px;
  color: #909399;
  margin: 0 0 16px 0;
}

.keyword-hints {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 8px;
}

.keyword-tag {
  font-size: 15px;
  padding: 6px 14px;
}

.text-hint {
  font-size: 16px;
  color: #606266;
  line-height: 1.8;
  margin: 0;
}

.flip-hint {
  margin-top: 20px;
  font-size: 12px;
  color: #909399;
  display: flex;
  align-items: center;
  gap: 4px;
}

.full-content {
  font-size: 16px;
  line-height: 1.8;
  color: #303133;
  text-align: center;
  word-break: break-all;
  margin: 0;
}

.rating-area {
  margin-top: 24px;
  text-align: center;
}

.rating-label {
  margin: 0 0 12px 0;
  font-size: 14px;
  color: #606266;
}

.rating-buttons {
  display: flex;
  justify-content: center;
  gap: 12px;
}

.rating-buttons .el-button {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 12px 24px;
  height: auto;
  min-width: 100px;
}

.rating-text {
  font-size: 14px;
  font-weight: 500;
}

.rating-sub {
  font-size: 11px;
  opacity: 0.7;
  margin-top: 4px;
}

.session-complete {
  padding: 40px 0;
}
</style>
