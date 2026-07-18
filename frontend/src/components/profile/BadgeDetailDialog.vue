<template>
  <el-dialog
    :model-value="visible"
    @update:model-value="$emit('update:visible', $event)"
    width="480px"
    :show-close="true"
    class="badge-detail-dialog"
    destroy-on-close
  >
    <div class="badge-detail" v-if="badge">
      <!-- 勋章大图 -->
      <div class="badge-detail-hero">
        <div class="badge-detail-icon" :style="iconStyle">
          <el-icon :size="44" color="#fff">
            <component :is="badge.definition.icon" />
          </el-icon>
        </div>
        <div class="badge-detail-info">
          <h3 class="badge-detail-name">{{ badge.definition.name }}</h3>
          <el-tag
            v-if="badge.currentTier !== 'none'"
            :type="tierTagType"
            effect="dark"
            round
          >
            {{ currentTierLabel }}
          </el-tag>
          <el-tag v-else type="info" effect="plain" round>
            未解锁
          </el-tag>
        </div>
      </div>

      <!-- 描述 -->
      <p class="badge-detail-description">{{ badge.definition.description }}</p>

      <!-- 进度区域 -->
      <div v-if="badge.currentTier !== 'none' && badge.nextTier" class="badge-detail-progress">
        <div class="badge-detail-progress-header">
          <span class="badge-detail-progress-label">
            距下一等级：{{ nextTierLabel }}
          </span>
          <span class="badge-detail-progress-value">{{ badge.progress }}%</span>
        </div>
        <el-progress
          :percentage="badge.progress"
          :stroke-width="10"
          :show-text="false"
          :color="progressColor"
        />
        <p class="badge-detail-progress-hint">
          还需 {{ nextTierThreshold - badge.currentCount }} 次达成
        </p>
      </div>

      <div v-else-if="badge.currentTier !== 'none' && !badge.nextTier" class="badge-detail-maxed">
        <el-icon :size="20" color="#FFD700"><Trophy /></el-icon>
        <span>已达最高等级！</span>
      </div>

      <div v-else class="badge-detail-locked-info">
        <p>完成 {{ firstTierThreshold }} 次即可解锁铜牌</p>
      </div>

      <!-- 历史事件 -->
      <div v-if="badge.latestEvents.length > 0" class="badge-detail-history">
        <h4 class="badge-detail-history-title">最近达成记录</h4>
        <el-timeline>
          <el-timeline-item
            v-for="event in badge.latestEvents"
            :key="event.id"
            :timestamp="formatTimestamp(event.timestamp)"
            placement="top"
            type="primary"
          >
            <span class="badge-detail-event-text">
              {{ getEventDescription(event) }}
            </span>
          </el-timeline-item>
        </el-timeline>
      </div>
    </div>
  </el-dialog>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Trophy } from '@element-plus/icons-vue'
import type { BadgeStatus, MemoryEvent } from '@/types'
import { TIER_VISUAL_CONFIG } from '@/constants/badges'

const props = defineProps<{
  badge: BadgeStatus | null
  visible: boolean
}>()

defineEmits<{
  'update:visible': [value: boolean]
}>()

const iconStyle = computed(() => {
  if (!props.badge) return {}
  const def = props.badge.definition
  if (props.badge.currentTier === 'none') {
    return { background: '#E4E7ED' }
  }
  return {
    background: `linear-gradient(135deg, ${def.gradientFrom} 0%, ${def.gradientTo} 100%)`,
  }
})

const currentTierLabel = computed(() => {
  if (!props.badge) return ''
  return TIER_VISUAL_CONFIG[props.badge.currentTier]?.label || ''
})

const nextTierLabel = computed(() => {
  if (!props.badge?.nextTier) return ''
  return TIER_VISUAL_CONFIG[props.badge.nextTier]?.label || ''
})

const tierTagType = computed(() => {
  const map: Record<string, 'info' | '' | 'warning' | 'success'> = {
    bronze: 'warning',
    silver: 'info',
    gold: 'warning',
    diamond: 'success',
  }
  return map[props.badge?.currentTier || ''] || 'info'
})

const progressColor = computed(() => {
  if (!props.badge) return '#4ECDC4'
  const def = props.badge.definition
  return def.gradientFrom
})

const nextTierThreshold = computed(() => {
  if (!props.badge?.nextTier || !props.badge) return 0
  const tierDef = props.badge.definition.tiers.find(t => t.tier === props.badge!.nextTier)
  return tierDef?.threshold ?? 0
})

const firstTierThreshold = computed(() => {
  if (!props.badge) return 0
  return props.badge.definition.tiers[0]?.threshold ?? 1
})

const getEventDescription = (event: MemoryEvent): string => {
  const data = event.data
  switch (event.eventType) {
    case 'streak_correct':
      return `连续答对 ${data.streak_length || 0} 题${data.mode ? `（${data.mode}模式）` : ''}`
    case 'first_mastery':
      return `首次掌握，得分 ${data.score || 0}${data.mode ? `（${data.mode}模式）` : ''}`
    case 'difficulty_breakthrough':
      return `难度突破，得分 ${data.score || 0}`
    case 'retention_confirmed':
      return `记忆保持，得分 ${data.score || 0}（第${data.review_stage || 0}轮）`
    case 'speed_milestone':
      return `记忆速度 ${data.speed === 'fast' ? '快速' : '中等'}（${data.attempts || 0}次内掌握）`
    case 'session_summary':
      return `完成训练：${data.total_questions || 0}题，正确率${data.correct_rate || 0}%`
    default:
      return ''
  }
}

const formatTimestamp = (ts: string): string => {
  try {
    const date = new Date(ts)
    if (isNaN(date.getTime())) return ts
    const now = new Date()
    const diff = now.getTime() - date.getTime()
    const minutes = Math.floor(diff / 60000)
    const hours = Math.floor(diff / 3600000)
    const days = Math.floor(diff / 86400000)

    if (minutes < 1) return '刚刚'
    if (minutes < 60) return `${minutes}分钟前`
    if (hours < 24) return `${hours}小时前`
    if (days < 7) return `${days}天前`
    return date.toLocaleDateString('zh-CN')
  } catch {
    return ts
  }
}
</script>

<style scoped>
.badge-detail {
  padding: 8px 0;
}

.badge-detail-hero {
  display: flex;
  align-items: center;
  gap: 20px;
  margin-bottom: 16px;
}

.badge-detail-icon {
  width: 80px;
  height: 80px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.12);
}

.badge-detail-info {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.badge-detail-name {
  margin: 0;
  font-size: 20px;
  font-weight: 700;
  color: #303133;
}

.badge-detail-description {
  margin: 0 0 20px;
  font-size: 14px;
  color: #606266;
  line-height: 1.6;
}

/* 进度区域 */
.badge-detail-progress {
  margin-bottom: 20px;
}

.badge-detail-progress-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.badge-detail-progress-label {
  font-size: 13px;
  color: #5D6D7E;
  font-weight: 500;
}

.badge-detail-progress-value {
  font-size: 13px;
  color: #4ECDC4;
  font-weight: 600;
}

.badge-detail-progress-hint {
  margin: 6px 0 0;
  font-size: 12px;
  color: #909399;
}

.badge-detail-maxed {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 16px;
  background: #FFFDF5;
  border-radius: 10px;
  margin-bottom: 20px;
  font-size: 14px;
  font-weight: 500;
  color: #B8860B;
}

.badge-detail-locked-info {
  padding: 12px 16px;
  background: #F5F7FA;
  border-radius: 10px;
  margin-bottom: 20px;
  text-align: center;
  font-size: 13px;
  color: #909399;
}

.badge-detail-locked-info p {
  margin: 0;
}

/* 历史记录 */
.badge-detail-history {
  border-top: 1px solid #EBEEF5;
  padding-top: 16px;
}

.badge-detail-history-title {
  margin: 0 0 12px;
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

.badge-detail-event-text {
  font-size: 13px;
  color: #606266;
}
</style>
