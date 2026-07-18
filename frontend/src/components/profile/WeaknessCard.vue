<template>
  <div class="weakness-card" :class="`severity-${weakness.severity}`">
    <div class="weakness-header">
      <div class="weakness-icon-area">
        <el-icon :size="22" :color="severityColor">
          <component :is="weakness.icon" />
        </el-icon>
      </div>
      <div class="weakness-title-area">
        <span class="weakness-title">{{ weakness.title }}</span>
        <el-tag :type="severityTagType" size="small" effect="plain">
          {{ severityLabel }}
        </el-tag>
      </div>
    </div>

    <p class="weakness-description">{{ weakness.description }}</p>

    <div class="weakness-suggestion">
      <el-icon :size="14" color="#4ECDC4"><InfoFilled /></el-icon>
      <span>{{ weakness.suggestion }}</span>
    </div>

    <div class="weakness-action">
      <el-button
        type="primary"
        size="small"
        round
        @click="$emit('action', weakness)"
      >
        {{ weakness.actionLabel }}
      </el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { InfoFilled } from '@element-plus/icons-vue'
import type { WeaknessItem } from '@/types'

const props = defineProps<{
  weakness: WeaknessItem
}>()

defineEmits<{
  action: [weakness: WeaknessItem]
}>()

const severityColor = computed(() => {
  const map: Record<string, string> = {
    high: '#FF6B6B',
    medium: '#FF9F43',
    low: '#5DADE2',
  }
  return map[props.weakness.severity] || '#909399'
})

const severityTagType = computed(() => {
  const map: Record<string, 'danger' | 'warning' | 'info'> = {
    high: 'danger',
    medium: 'warning',
    low: 'info',
  }
  return map[props.weakness.severity] || 'info'
})

const severityLabel = computed(() => {
  const map: Record<string, string> = {
    high: '需关注',
    medium: '可改进',
    low: '小提示',
  }
  return map[props.weakness.severity] || '提示'
})
</script>

<style scoped>
.weakness-card {
  padding: 16px;
  border-radius: 12px;
  border: 1px solid;
  transition: all 0.3s ease;
}

.weakness-card:hover {
  transform: translateX(4px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.06);
}

.severity-high {
  background: #FFF5F5;
  border-color: #FFD1D1;
}
.severity-high:hover {
  border-color: #FF8E8E;
}

.severity-medium {
  background: #FFF7F0;
  border-color: #FFE3CC;
}
.severity-medium:hover {
  border-color: #FFB976;
}

.severity-low {
  background: #F2F9FC;
  border-color: #D4E6F1;
}
.severity-low:hover {
  border-color: #85C1E9;
}

.weakness-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 8px;
}

.weakness-icon-area {
  width: 36px;
  height: 36px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(255, 255, 255, 0.6);
  flex-shrink: 0;
}

.weakness-title-area {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 1;
  min-width: 0;
}

.weakness-title {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

.weakness-description {
  margin: 0 0 8px;
  font-size: 13px;
  color: #606266;
  line-height: 1.6;
  padding-left: 46px;
}

.weakness-suggestion {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  font-size: 12px;
  color: #5D6D7E;
  line-height: 1.5;
  margin-bottom: 12px;
  padding-left: 46px;
}

.weakness-suggestion .el-icon {
  flex-shrink: 0;
  margin-top: 2px;
}

.weakness-action {
  padding-left: 46px;
}
</style>
