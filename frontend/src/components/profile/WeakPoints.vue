<template>
  <el-card>
    <template #header>
      <div class="card-header">
        <span>薄弱知识点</span>
        <el-tag v-if="weakPoints.length > 0" type="danger" size="small">
          {{ weakPoints.length }} 个
        </el-tag>
      </div>
    </template>

    <div v-if="weakPoints.length > 0">
      <el-alert
        title="以下知识点掌握度较低，建议重点复习"
        type="warning"
        :closable="false"
        style="margin-bottom: 16px"
      />

      <div class="weak-point-list">
        <div
          v-for="point in weakPoints"
          :key="point.chunkId"
          class="weak-point-item"
        >
          <div class="weak-point-header">
            <span class="weak-point-title">
              {{ point.contentTitle || '未命名内容' }}
            </span>
            <el-tag type="danger" size="small">
              掌握度 {{ Math.round(point.masteryLevel) }}%
            </el-tag>
          </div>

          <p v-if="point.chunkContent" class="weak-point-content">
            {{ point.chunkContent }}
          </p>

          <div class="weak-point-stats">
            <span>尝试 {{ point.attemptCount }} 次</span>
            <span>正确 {{ point.correctCount }} 次</span>
            <span>平均分 {{ point.avgScore.toFixed(0) }}</span>
          </div>

          <el-progress
            :percentage="point.masteryLevel"
            :color="getProgressColor(point.masteryLevel)"
            :stroke-width="6"
            :show-text="false"
          />
        </div>
      </div>
    </div>

    <el-empty v-else description="暂无薄弱知识点，继续保持！" />
  </el-card>
</template>

<script setup lang="ts">
import type { WeakPointDetail } from '@/types'

defineProps<{
  weakPoints: WeakPointDetail[]
}>()

const getProgressColor = (level: number) => {
  if (level >= 60) return '#E6A23C'
  if (level >= 30) return '#F56C6C'
  return '#C45656'
}
</script>

<style scoped>
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 500;
}

.weak-point-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.weak-point-item {
  padding: 12px;
  background: #fef0f0;
  border-radius: 8px;
  border: 1px solid #fde2e2;
}

.weak-point-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.weak-point-title {
  font-size: 14px;
  font-weight: 500;
  color: #303133;
}

.weak-point-content {
  margin: 0 0 8px;
  font-size: 13px;
  color: #606266;
  line-height: 1.5;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.weak-point-stats {
  display: flex;
  gap: 16px;
  margin-bottom: 8px;
  font-size: 12px;
  color: #909399;
}
</style>
