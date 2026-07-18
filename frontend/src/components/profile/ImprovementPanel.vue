<template>
  <div class="improvement-panel">
    <div v-if="weaknesses.length > 0" class="weakness-list">
      <WeaknessCard
        v-for="(weakness, index) in weaknesses"
        :key="index"
        :weakness="weakness"
        @action="handleAction"
      />
    </div>
    <div v-else class="improvement-empty">
      <el-icon :size="48" color="#4ECDC4"><CircleCheckFilled /></el-icon>
      <p class="improvement-empty-title">暂无薄弱环节</p>
      <p class="improvement-empty-desc">继续保持当前的学习节奏！</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { CircleCheckFilled } from '@element-plus/icons-vue'
import type { WeaknessItem } from '@/types'
import WeaknessCard from './WeaknessCard.vue'

defineProps<{
  weaknesses: WeaknessItem[]
}>()

const emit = defineEmits<{
  action: [weakness: WeaknessItem]
}>()

const handleAction = (weakness: WeaknessItem) => {
  emit('action', weakness)
}
</script>

<style scoped>
.weakness-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.improvement-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 48px 20px;
}

.improvement-empty-title {
  margin: 16px 0 4px;
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.improvement-empty-desc {
  margin: 0;
  font-size: 13px;
  color: #909399;
}
</style>
