<template>
  <div v-if="loading" class="loading-state">
    <el-skeleton :rows="5" animated />
  </div>

  <div v-else-if="reviews.length === 0" class="empty-state">
    <el-empty description="今天没有需要复习的内容" />
    <el-button type="primary" @click="$router.push('/training')">
      去训练
    </el-button>
  </div>

  <div v-else class="review-list">
    <el-timeline>
      <el-timeline-item
        v-for="item in reviews"
        :key="item.chunkId"
        :type="retentionType(item.retentionRate)"
        :timestamp="formatDate(item.nextReviewAt)"
      >
        <el-card class="review-item">
          <p class="content-text">{{ item.content }}</p>
          <div class="review-stats">
            <el-tag size="small">已复习 {{ item.reviewCount }} 次</el-tag>
            <el-tag size="small" :type="retentionType(item.retentionRate)">
              记忆保持率: {{ Math.round(item.retentionRate * 100) }}%
            </el-tag>
          </div>
          <div class="review-actions">
            <span class="action-label">这次复习表现如何？</span>
            <el-button-group>
              <el-button type="danger" size="small" @click="$emit('schedule', item.chunkId, 'bad')">
                <el-icon><CircleClose /></el-icon>
                困难
              </el-button>
              <el-button type="warning" size="small" @click="$emit('schedule', item.chunkId, 'medium')">
                <el-icon><Warning /></el-icon>
                一般
              </el-button>
              <el-button type="success" size="small" @click="$emit('schedule', item.chunkId, 'good')">
                <el-icon><CircleCheck /></el-icon>
                轻松
              </el-button>
            </el-button-group>
          </div>
        </el-card>
      </el-timeline-item>
    </el-timeline>
  </div>
</template>

<script setup lang="ts">
import type { ReviewItem } from '@/types'

defineProps<{
  reviews: ReviewItem[]
  loading: boolean
}>()

defineEmits<{
  schedule: [chunkId: string, performance: 'good' | 'medium' | 'bad']
}>()

const retentionType = (rate: number) => {
  if (rate >= 0.8) return 'success'
  if (rate >= 0.5) return 'warning'
  return 'danger'
}

const formatDate = (dateStr: string) => {
  if (!dateStr) return '未知时间'
  const date = new Date(dateStr)
  if (isNaN(date.getTime())) return '未知时间'
  return date.toLocaleString('zh-CN')
}
</script>

<style scoped>
.loading-state, .empty-state {
  padding: 40px;
  text-align: center;
}

.empty-state .el-button {
  margin-top: 20px;
}

.review-list {
  padding: 20px;
}

.review-item {
  margin-bottom: 10px;
}

.content-text {
  font-size: 16px;
  line-height: 1.6;
  margin-bottom: 15px;
}

.review-stats {
  display: flex;
  gap: 10px;
  margin-bottom: 15px;
}

.review-actions {
  display: flex;
  align-items: center;
  gap: 15px;
  padding-top: 15px;
  border-top: 1px solid #ebeef5;
}

.action-label {
  color: #606266;
  font-size: 14px;
}
</style>
