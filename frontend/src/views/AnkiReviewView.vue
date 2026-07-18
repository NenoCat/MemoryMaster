<template>
  <div class="anki-review">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>Anki 闪卡复习</span>
          <div class="header-stats">
            <el-tag type="warning" size="large">
              待复习: {{ dueCards.length }} 张
            </el-tag>
            <el-tag type="success" size="large" v-if="reviewedCount > 0">
              已复习: {{ reviewedCount }} 张
            </el-tag>
          </div>
        </div>
      </template>

      <div v-if="loading" class="loading-area">
        <el-skeleton :rows="5" animated />
      </div>

      <div v-else-if="dueCards.length === 0 && !currentCard" class="empty-area">
        <el-empty description="暂无待复习的 Anki 卡片" :image-size="80">
          <el-button type="primary" @click="loadDueCards">刷新</el-button>
        </el-empty>
      </div>

      <div v-else-if="currentCard" class="review-area">
        <!-- 进度条 -->
        <el-progress
          :percentage="reviewProgress"
          :stroke-width="8"
          :format="() => `${reviewedCount + 1}/${dueCards.length + reviewedCount}`"
          class="review-progress"
        />

        <!-- 卡片区域 -->
        <div class="flashcard-container" @click="flipCard">
          <div class="flashcard" :class="{ 'is-flipped': isFlipped }">
            <div class="flashcard-front">
              <div class="card-type-badge">
                <el-tag size="small" :type="currentCard.cardType === 'cloze' ? 'warning' : 'success'">
                  {{ currentCard.cardType === 'cloze' ? '填空卡' : '问答卡' }}
                </el-tag>
              </div>
              <p class="flashcard-text">{{ currentCard.front }}</p>
              <p class="flip-hint">点击翻转查看答案</p>
            </div>
            <div class="flashcard-back">
              <div class="card-type-badge">
                <el-tag size="small" type="info">答案</el-tag>
              </div>
              <p class="flashcard-text">{{ currentCard.back }}</p>
            </div>
          </div>
        </div>

        <!-- 评分按钮 -->
        <transition name="el-fade-in">
          <div v-if="isFlipped" class="rating-area">
            <p class="rating-label">你掌握得如何？</p>
            <div class="rating-buttons">
              <el-button
                type="danger"
                size="large"
                @click.stop="submitRating(1)"
                :loading="submitting"
              >
                <span class="rating-text">忘了</span>
                <span class="rating-sub">1</span>
              </el-button>
              <el-button
                type="warning"
                size="large"
                @click.stop="submitRating(2)"
                :loading="submitting"
              >
                <span class="rating-text">困难</span>
                <span class="rating-sub">2</span>
              </el-button>
              <el-button
                type="primary"
                size="large"
                @click.stop="submitRating(3)"
                :loading="submitting"
              >
                <span class="rating-text">一般</span>
                <span class="rating-sub">3</span>
              </el-button>
              <el-button
                type="success"
                size="large"
                @click.stop="submitRating(4)"
                :loading="submitting"
              >
                <span class="rating-text">轻松</span>
                <span class="rating-sub">4</span>
              </el-button>
            </div>
          </div>
        </transition>

        <!-- 间隔反馈 -->
        <transition name="el-fade-in">
          <div v-if="lastReviewResult" class="feedback-area">
            <el-alert
              :title="`下次复习间隔: ${lastReviewResult.newInterval}天`"
              :type="lastReviewResult.newInterval > lastReviewResult.prevInterval ? 'success' : 'warning'"
              :description="getIntervalDescription(lastReviewResult)"
              show-icon
              :closable="false"
            />
          </div>
        </transition>
      </div>

      <!-- 复习完成 -->
      <div v-else-if="reviewedCount > 0 && dueCards.length === 0" class="complete-area">
        <el-result icon="success" title="复习完成！" :sub-title="`你已复习 ${reviewedCount} 张卡片`">
          <template #extra>
            <el-button type="primary" @click="loadDueCards">继续复习</el-button>
          </template>
        </el-result>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import type { AnkiCard, AnkiReviewResponse } from '@/types'
import { ankiApi } from '@/api/anki'

const dueCards = ref<AnkiCard[]>([])
const loading = ref(false)
const submitting = ref(false)
const isFlipped = ref(false)
const reviewedCount = ref(0)
const lastReviewResult = ref<AnkiReviewResponse | null>(null)

const currentCard = computed(() => dueCards.value[0] || null)
const reviewProgress = computed(() => {
  const total = dueCards.value.length + reviewedCount.value
  if (total === 0) return 0
  return Math.round((reviewedCount.value / total) * 100)
})

const loadDueCards = async () => {
  loading.value = true
  isFlipped.value = false
  lastReviewResult.value = null
  try {
    const result = await ankiApi.getDueCards()
    dueCards.value = result.cards
  } catch (error) {
    console.error('获取待复习卡片失败:', error)
    dueCards.value = []
  } finally {
    loading.value = false
  }
}

const flipCard = () => {
  if (!isFlipped.value) {
    isFlipped.value = true
  }
}

const submitRating = async (rating: 1 | 2 | 3 | 4) => {
  if (!currentCard.value) return
  submitting.value = true

  try {
    const result = await ankiApi.submitReview(currentCard.value.id, rating)
    lastReviewResult.value = result
    reviewedCount.value++
    dueCards.value.shift()
    isFlipped.value = false

    const ratingLabels: Record<number, string> = { 1: '忘了', 2: '困难', 3: '一般', 4: '轻松' }
    ElMessage.success(`评分「${ratingLabels[rating]}」已记录`)

    if (dueCards.value.length === 0) {
      setTimeout(() => loadDueCards(), 2000)
    }
  } catch (error) {
    console.error('提交评分失败:', error)
    ElMessage.error('提交评分失败')
  } finally {
    submitting.value = false
  }
}

const getIntervalDescription = (result: AnkiReviewResponse) => {
  if (result.newInterval > result.prevInterval) {
    return '表现不错，复习间隔已延长'
  } else if (result.newInterval < result.prevInterval) {
    return '需要加强，复习间隔已缩短'
  }
  return '保持当前复习节奏'
}

onMounted(() => {
  loadDueCards()
})
</script>

<style scoped>
.anki-review {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-stats {
  display: flex;
  gap: 10px;
}

.loading-area,
.empty-area {
  padding: 40px 0;
  text-align: center;
}

.review-progress {
  margin-bottom: 20px;
}

.flashcard-container {
  perspective: 1000px;
  cursor: pointer;
  margin: 0 auto;
  max-width: 500px;
}

.flashcard {
  position: relative;
  min-height: 220px;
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
  min-height: 220px;
  border-radius: 12px;
  padding: 24px;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  box-sizing: border-box;
}

.flashcard-front {
  background: linear-gradient(135deg, #e8f4fd, #d6eaf8);
  border: 1px solid #b3d9f2;
}

.flashcard-back {
  background: linear-gradient(135deg, #e8f8e8, #d5f0d5);
  border: 1px solid #a3d9a3;
  transform: rotateY(180deg);
}

.card-type-badge {
  position: absolute;
  top: 12px;
  left: 12px;
}

.flashcard-text {
  font-size: 16px;
  line-height: 1.8;
  color: #303133;
  text-align: center;
  word-break: break-all;
}

.flip-hint {
  margin-top: 16px;
  font-size: 12px;
  color: #909399;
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
  padding: 12px 20px;
  height: auto;
}

.rating-text {
  font-size: 14px;
  font-weight: 500;
}

.rating-sub {
  font-size: 11px;
  opacity: 0.7;
  margin-top: 2px;
}

.feedback-area {
  margin-top: 16px;
  max-width: 500px;
  margin-left: auto;
  margin-right: auto;
}

.complete-area {
  padding: 20px 0;
}
</style>
