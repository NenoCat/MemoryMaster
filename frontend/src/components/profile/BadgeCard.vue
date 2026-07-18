<template>
  <div
    class="badge-card"
    :class="[tierClass, { 'badge-locked': isLocked }]"
    @click="$emit('click')"
  >
    <el-tooltip
      :content="tooltipText"
      placement="top"
      :disabled="false"
    >
      <div class="badge-card-inner">
        <!-- 勋章图标 -->
        <div class="badge-icon-wrapper" :style="iconWrapperStyle">
          <el-icon :size="28" class="badge-icon">
            <component :is="badge.definition.icon" />
          </el-icon>
          <!-- 未解锁遮罩 -->
          <div v-if="isLocked" class="badge-lock-overlay">
            <el-icon :size="20" color="#909399"><Lock /></el-icon>
          </div>
        </div>

        <!-- 勋章名称 -->
        <div class="badge-name">{{ badge.definition.name }}</div>

        <!-- 等级标签 -->
        <div v-if="!isLocked" class="badge-tier-label">
          {{ currentTierLabel }}
        </div>
        <div v-else class="badge-tier-label badge-tier-locked">
          未解锁
        </div>

        <!-- 进度条 -->
        <div v-if="!isMaxTier" class="badge-progress">
          <div class="badge-progress-bar" :style="progressBarStyle" />
        </div>
        <div v-else-if="!isLocked" class="badge-max-indicator">
          MAX
        </div>
      </div>
    </el-tooltip>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Lock } from '@element-plus/icons-vue'
import type { BadgeStatus } from '@/types'
import { TIER_VISUAL_CONFIG } from '@/constants/badges'

const props = defineProps<{
  badge: BadgeStatus
}>()

defineEmits<{
  click: []
}>()

const isLocked = computed(() => props.badge.currentTier === 'none')
const isMaxTier = computed(() => props.badge.nextTier === null && !isLocked.value)

const tierClass = computed(() => {
  if (isLocked.value) return 'badge-tier-none'
  return `badge-tier-${props.badge.currentTier}`
})

const currentTierLabel = computed(() => {
  const config = TIER_VISUAL_CONFIG[props.badge.currentTier]
  return config?.label || ''
})

const tooltipText = computed(() => {
  if (isLocked.value) {
    return `${props.badge.definition.name} - 完成 ${props.badge.definition.tiers[0]?.threshold || 1} 次即可解锁`
  }
  if (isMaxTier.value) {
    return `${props.badge.definition.name} - 已达最高等级`
  }
  const nextTierConfig = TIER_VISUAL_CONFIG[props.badge.nextTier || '']
  const nextThreshold = props.badge.definition.tiers.find(t => t.tier === props.badge.nextTier)?.threshold ?? 0
  const remaining = nextThreshold - props.badge.currentCount
  return `${props.badge.definition.name} - 距${nextTierConfig?.label || '下一等级'}还需 ${remaining} 次`
})

const iconWrapperStyle = computed(() => {
  const def = props.badge.definition
  if (isLocked.value) {
    return {
      background: '#E4E7ED',
    }
  }
  return {
    background: `linear-gradient(135deg, ${def.gradientFrom} 0%, ${def.gradientTo} 100%)`,
  }
})

const progressBarStyle = computed(() => {
  const def = props.badge.definition
  return {
    width: `${Math.min(Math.max(props.badge.progress, 0), 100)}%`,
    background: `linear-gradient(90deg, ${def.gradientFrom} 0%, ${def.gradientTo} 100%)`,
  }
})
</script>

<style scoped>
.badge-card {
  width: 130px;
  padding: 16px 12px 12px;
  border-radius: 16px;
  background: #fff;
  border: 2px solid transparent;
  cursor: pointer;
  transition: all 0.3s ease;
  text-align: center;
  position: relative;
}

.badge-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
}

.badge-card-inner {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
}

/* ---- 勋章图标 ---- */
.badge-icon-wrapper {
  width: 56px;
  height: 56px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  transition: box-shadow 0.3s ease;
  margin-bottom: 4px;
}

.badge-icon {
  color: #fff;
}

.badge-lock-overlay {
  position: absolute;
  inset: 0;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.65);
  display: flex;
  align-items: center;
  justify-content: center;
}

/* ---- 名称 ---- */
.badge-name {
  font-size: 13px;
  font-weight: 600;
  color: #303133;
  line-height: 1.3;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 100%;
}

/* ---- 等级标签 ---- */
.badge-tier-label {
  font-size: 11px;
  font-weight: 500;
  padding: 1px 8px;
  border-radius: 8px;
  line-height: 1.6;
}

.badge-tier-locked {
  color: #909399;
  background: #F5F7FA;
}

/* ---- 进度条 ---- */
.badge-progress {
  width: 80%;
  height: 4px;
  border-radius: 2px;
  background: #EBEEF5;
  overflow: hidden;
  margin-top: 4px;
}

.badge-progress-bar {
  height: 100%;
  border-radius: 2px;
  transition: width 0.6s ease;
}

.badge-max-indicator {
  font-size: 10px;
  font-weight: 700;
  color: #FFD700;
  letter-spacing: 1px;
  margin-top: 4px;
}

/* ==================== 各等级视觉效果 ==================== */

.badge-tier-none {
  opacity: 0.6;
}
.badge-tier-none .badge-icon-wrapper {
  box-shadow: none;
}

.badge-tier-bronze {
  border-color: #CD7F32;
  background: #FFFDF8;
}
.badge-tier-bronze .badge-icon-wrapper {
  box-shadow: 0 0 8px rgba(205, 127, 50, 0.3);
}
.badge-tier-bronze .badge-tier-label {
  color: #CD7F32;
  background: rgba(205, 127, 50, 0.1);
}

.badge-tier-silver {
  border-color: #C0C0C0;
  background: #FAFAFA;
}
.badge-tier-silver .badge-icon-wrapper {
  box-shadow: 0 0 10px rgba(192, 192, 192, 0.4);
  animation: silver-shine 3s ease-in-out infinite;
}
.badge-tier-silver .badge-tier-label {
  color: #7F8C8D;
  background: rgba(192, 192, 192, 0.15);
}

.badge-tier-gold {
  border-color: #FFD700;
  background: #FFFDF5;
}
.badge-tier-gold .badge-icon-wrapper {
  box-shadow: 0 0 12px rgba(255, 215, 0, 0.4);
  animation: gold-pulse 2s ease-in-out infinite;
}
.badge-tier-gold .badge-tier-label {
  color: #B8860B;
  background: rgba(255, 215, 0, 0.12);
}

.badge-tier-diamond {
  border-color: #B9F2FF;
  background: #F8FFFF;
  animation: diamond-rainbow 4s ease-in-out infinite;
}
.badge-tier-diamond .badge-icon-wrapper {
  box-shadow: 0 0 16px rgba(185, 242, 255, 0.5);
  animation: diamond-glow 2s ease-in-out infinite;
}
.badge-tier-diamond .badge-tier-label {
  color: #2980B9;
  background: rgba(185, 242, 255, 0.2);
}

/* ==================== 动画 ==================== */

@keyframes silver-shine {
  0%, 100% { box-shadow: 0 0 8px rgba(192, 192, 192, 0.3); }
  50% { box-shadow: 0 0 16px rgba(220, 220, 220, 0.6); }
}

@keyframes gold-pulse {
  0%, 100% { box-shadow: 0 0 8px rgba(255, 215, 0, 0.3); }
  50% { box-shadow: 0 0 20px rgba(255, 215, 0, 0.7); }
}

@keyframes diamond-rainbow {
  0%, 100% { border-color: #B9F2FF; }
  25% { border-color: #E0B0FF; }
  50% { border-color: #B9F2FF; }
  75% { border-color: #98FB98; }
}

@keyframes diamond-glow {
  0%, 100% { box-shadow: 0 0 12px rgba(185, 242, 255, 0.4); }
  50% { box-shadow: 0 0 24px rgba(185, 242, 255, 0.8); }
}
</style>
