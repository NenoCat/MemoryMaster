<template>
  <el-card class="learning-style-card">
    <template #header>
      <div class="card-header">
        <el-icon><User /></el-icon>
        <span>学习画像</span>
      </div>
    </template>
    <div class="profile-overview" v-if="profile">
      <div class="profile-item">
        <span class="label">学习风格</span>
        <el-tag size="large" :type="styleType">{{ learningStyleText }}</el-tag>
      </div>
      <div class="profile-item">
        <span class="label">记忆速度</span>
        <el-rate :model-value="speedStars" disabled show-score :colors="['#99A9BF', '#F7BA2A', '#FF9900']" />
      </div>
      <div class="profile-item">
        <span class="label">记忆持久度</span>
        <el-progress :percentage="retentionPercentage" :color="retentionColor" />
      </div>
      <div class="profile-item">
        <span class="label">学习稳定性</span>
        <el-tag :type="stabilityType">{{ stabilityText }}</el-tag>
      </div>
      <div class="profile-item">
        <span class="label">进步趋势</span>
        <el-tag :type="trendType">{{ trendText }}</el-tag>
      </div>

      <!-- 优势 -->
      <div class="profile-section" v-if="profile.strengths && profile.strengths.length > 0">
        <div class="section-title">
          <el-icon color="#67C23A"><TrophyBase /></el-icon>
          <span>学习优势</span>
        </div>
        <div class="tag-list">
          <el-tag
            v-for="strength in profile.strengths"
            :key="strength"
            type="success"
            size="small"
            class="tag-item"
          >
            {{ strength }}
          </el-tag>
        </div>
      </div>

      <!-- 薄弱点 -->
      <div class="profile-section" v-if="profile.weakPoints && profile.weakPoints.length > 0">
        <div class="section-title">
          <el-icon color="#F56C6C"><WarningFilled /></el-icon>
          <span>需要加强</span>
        </div>
        <div class="tag-list">
          <el-tag
            v-for="weak in profile.weakPoints"
            :key="weak"
            type="danger"
            size="small"
            class="tag-item"
          >
            {{ weak }}
          </el-tag>
        </div>
      </div>
    </div>
    <div v-else class="empty-state">
      <el-empty description="暂无学习画像数据" />
    </div>
  </el-card>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { User, TrophyBase, WarningFilled } from '@element-plus/icons-vue'
import type { UserProfile } from '@/types'

const props = defineProps<{
  profile: UserProfile | null
}>()

const learningStyleText = computed(() => {
  const styleMap: Record<string, string> = {
    visual: '视觉型学习者',
    auditory: '听觉型学习者',
    reading: '读写型学习者',
    mixed: '混合型学习者',
  }
  return styleMap[props.profile?.learningStyle || 'mixed'] || '混合型学习者'
})

const styleType = computed(() => {
  const typeMap: Record<string, string> = {
    visual: 'success',
    auditory: 'warning',
    reading: 'primary',
    mixed: 'info',
  }
  return typeMap[props.profile?.learningStyle || 'mixed'] || 'info'
})

const speedStars = computed(() => {
  const speedMap: Record<string, number> = {
    fast: 5,
    medium: 3,
    slow: 1,
  }
  return speedMap[props.profile?.memorySpeed || 'medium'] || 3
})

const retentionPercentage = computed(() => {
  const retentionMap: Record<string, number> = {
    short: 30,
    medium: 60,
    long: 90,
  }
  return retentionMap[props.profile?.memoryRetention || 'medium']
})

const retentionColor = computed(() => {
  const retention = props.profile?.memoryRetention
  if (retention === 'long') return '#67C23A'
  if (retention === 'medium') return '#E6A23C'
  return '#F56C6C'
})

const stabilityText = computed(() => {
  const stabilityMap: Record<string, string> = {
    high: '高',
    medium: '中',
    low: '低',
  }
  return `稳定性${stabilityMap[props.profile?.stability || 'medium']}`
})

const stabilityType = computed(() => {
  const typeMap: Record<string, string> = {
    high: 'success',
    medium: 'warning',
    low: 'danger',
  }
  return typeMap[props.profile?.stability || 'medium']
})

const trendText = computed(() => {
  const trendMap: Record<string, string> = {
    up: '上升中',
    stable: '保持稳定',
    down: '需要努力',
  }
  return trendMap[props.profile?.trend || 'stable']
})

const trendType = computed(() => {
  const typeMap: Record<string, string> = {
    up: 'success',
    stable: 'info',
    down: 'danger',
  }
  return typeMap[props.profile?.trend || 'stable']
})
</script>

<style scoped>
.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 500;
}

.profile-overview {
  padding: 10px;
}

.profile-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 15px 0;
  border-bottom: 1px solid #ebeef5;
}

.profile-item:last-child {
  border-bottom: none;
}

.profile-item .label {
  color: #606266;
}

.profile-section {
  padding: 14px 0 6px;
  border-top: 1px solid #ebeef5;
  margin-top: 8px;
}

.section-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  font-weight: 500;
  color: #303133;
  margin-bottom: 10px;
}

.tag-list {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.tag-item {
  cursor: default;
}

.empty-state {
  padding: 20px;
}
</style>
