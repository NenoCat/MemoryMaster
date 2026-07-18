<template>
  <el-card>
    <template #header>
      <div class="card-header">
        <span>知识掌握图谱</span>
        <el-tag v-if="knowledgeMastery.length > 0" type="info" size="small">
          共 {{ knowledgeMastery.length }} 个知识点
        </el-tag>
      </div>
    </template>

    <div v-if="knowledgeMastery.length > 0" class="mastery-overview">
      <el-row :gutter="16" class="summary-row">
        <el-col :span="8">
          <div class="summary-item mastered">
            <div class="summary-count">{{ masteredCount }}</div>
            <div class="summary-label">已掌握</div>
          </div>
        </el-col>
        <el-col :span="8">
          <div class="summary-item learning">
            <div class="summary-count">{{ learningCount }}</div>
            <div class="summary-label">学习中</div>
          </div>
        </el-col>
        <el-col :span="8">
          <div class="summary-item weak">
            <div class="summary-count">{{ weakCount }}</div>
            <div class="summary-label">薄弱</div>
          </div>
        </el-col>
      </el-row>

      <div class="mastery-list">
        <div
          v-for="item in sortedMastery"
          :key="item.chunkId"
          class="mastery-item"
        >
          <div class="mastery-info">
            <span class="mastery-title">{{ item.contentTitle || item.chunkId.slice(0, 8) }}</span>
            <el-tag :type="getMasteryTagType(item)" size="small">
              {{ getMasteryLabel(item) }}
            </el-tag>
          </div>
          <el-progress
            :percentage="item.masteryLevel"
            :color="getMasteryColor(item.masteryLevel)"
            :stroke-width="8"
            :show-text="true"
            :format="(p: number) => `${Math.round(p)}%`"
          />
          <div class="mastery-meta">
            <span>尝试 {{ item.attemptCount }} 次</span>
            <span>平均分 {{ item.avgScore.toFixed(0) }}</span>
            <span>最高分 {{ item.bestScore.toFixed(0) }}</span>
          </div>
        </div>
      </div>
    </div>

    <el-empty v-else description="暂无知识掌握数据，开始训练后将自动记录" />
  </el-card>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { KnowledgeMastery } from '@/types'

const props = defineProps<{
  knowledgeMastery: KnowledgeMastery[]
}>()

const masteredCount = computed(() => props.knowledgeMastery.filter(m => m.isMastered).length)
const weakCount = computed(() => props.knowledgeMastery.filter(m => m.isWeakPoint).length)
const learningCount = computed(() => props.knowledgeMastery.length - masteredCount.value - weakCount.value)

const sortedMastery = computed(() =>
  [...props.knowledgeMastery].sort((a, b) => a.masteryLevel - b.masteryLevel)
)

const getMasteryColor = (level: number) => {
  if (level >= 80) return '#67C23A'
  if (level >= 40) return '#E6A23C'
  return '#F56C6C'
}

const getMasteryTagType = (item: KnowledgeMastery) => {
  if (item.isMastered) return 'success'
  if (item.isWeakPoint) return 'danger'
  return 'warning'
}

const getMasteryLabel = (item: KnowledgeMastery) => {
  if (item.isMastered) return '已掌握'
  if (item.isWeakPoint) return '薄弱'
  return '学习中'
}
</script>

<style scoped>
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 500;
}

.summary-row {
  margin-bottom: 20px;
}

.summary-item {
  text-align: center;
  padding: 12px;
  border-radius: 8px;
}

.summary-item.mastered {
  background: #f0f9eb;
}

.summary-item.learning {
  background: #fdf6ec;
}

.summary-item.weak {
  background: #fef0f0;
}

.summary-count {
  font-size: 28px;
  font-weight: 700;
  line-height: 1.2;
}

.mastered .summary-count {
  color: #67C23A;
}

.learning .summary-count {
  color: #E6A23C;
}

.weak .summary-count {
  color: #F56C6C;
}

.summary-label {
  font-size: 13px;
  color: #909399;
  margin-top: 4px;
}

.mastery-list {
  max-height: 400px;
  overflow-y: auto;
}

.mastery-item {
  padding: 12px 0;
  border-bottom: 1px solid #f0f0f0;
}

.mastery-item:last-child {
  border-bottom: none;
}

.mastery-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.mastery-title {
  font-size: 14px;
  color: #303133;
  font-weight: 500;
}

.mastery-meta {
  display: flex;
  gap: 16px;
  margin-top: 6px;
  font-size: 12px;
  color: #909399;
}
</style>
