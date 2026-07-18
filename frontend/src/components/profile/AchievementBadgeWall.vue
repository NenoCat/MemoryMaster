<template>
  <el-card class="achievement-badge-wall">
    <template #header>
      <div class="wall-header">
        <span class="wall-title">成就勋章墙</span>
        <div class="wall-tabs">
          <el-button-group>
            <el-button
              :type="activeSide === 'front' ? 'primary' : 'default'"
              size="small"
              @click="switchSide('front')"
            >
              <el-icon class="wall-tab-icon"><Trophy /></el-icon>
              勋章成就
            </el-button>
            <el-button
              :type="activeSide === 'back' ? 'primary' : 'default'"
              size="small"
              @click="switchSide('back')"
            >
              <el-icon class="wall-tab-icon"><Warning /></el-icon>
              待改进
              <el-badge
                v-if="weaknessCount > 0"
                :value="weaknessCount"
                :max="9"
                class="wall-tab-badge"
              />
            </el-button>
          </el-button-group>
        </div>
      </div>
    </template>

    <div class="wall-content">
      <!-- 正面: 勋章网格 -->
      <transition name="flip" mode="out-in">
        <div v-if="activeSide === 'front'" key="front" class="wall-front">
          <!-- 摘要统计 -->
          <div class="wall-summary">
            <div class="summary-item">
              <span class="summary-count text-gold">{{ unlockedCount }}</span>
              <span class="summary-label">已解锁</span>
            </div>
            <div class="summary-divider" />
            <div class="summary-item">
              <span class="summary-count text-muted">{{ lockedCount }}</span>
              <span class="summary-label">未解锁</span>
            </div>
            <div class="summary-divider" />
            <div class="summary-item">
              <span class="summary-count text-primary">{{ maxTierCount }}</span>
              <span class="summary-label">满级</span>
            </div>
          </div>

          <BadgeGrid :badges="badgeStatuses" @badge-click="openBadgeDetail" />
        </div>

        <!-- 背面: 改进面板 -->
        <div v-else key="back" class="wall-back">
          <ImprovementPanel :weaknesses="weaknessItems" @action="handleWeaknessAction" />
        </div>
      </transition>
    </div>

    <!-- 勋章详情弹窗 -->
    <BadgeDetailDialog
      v-model:visible="detailDialogVisible"
      :badge="selectedBadge"
    />
  </el-card>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import { Trophy, Warning } from '@element-plus/icons-vue'
import { useProfileStore } from '@/stores/profile'
import type { BadgeStatus, WeaknessItem } from '@/types'
import BadgeGrid from './BadgeGrid.vue'
import ImprovementPanel from './ImprovementPanel.vue'
import BadgeDetailDialog from './BadgeDetailDialog.vue'

const router = useRouter()
const profileStore = useProfileStore()

const activeSide = ref<'front' | 'back'>('front')
const detailDialogVisible = ref(false)
const selectedBadge = ref<BadgeStatus | null>(null)

const badgeStatuses = computed(() => profileStore.badgeStatuses)
const weaknessItems = computed(() => profileStore.weaknessItems)

const unlockedCount = computed(() =>
  badgeStatuses.value.filter(b => b.currentTier !== 'none').length
)

const lockedCount = computed(() =>
  badgeStatuses.value.filter(b => b.currentTier === 'none').length
)

const maxTierCount = computed(() =>
  badgeStatuses.value.filter(b => b.nextTier === null && b.currentTier !== 'none').length
)

const weaknessCount = computed(() => weaknessItems.value.length)

const switchSide = (side: 'front' | 'back') => {
  activeSide.value = side
}

const openBadgeDetail = (badge: BadgeStatus) => {
  selectedBadge.value = badge
  detailDialogVisible.value = true
}

const handleWeaknessAction = (weakness: WeaknessItem) => {
  // 根据薄弱项类型路由到不同页面
  if (weakness.actionRoute) {
    router.push(weakness.actionRoute)
  } else {
    // 默认跳转到训练页面
    router.push('/training')
  }
}
</script>

<style scoped>
.wall-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.wall-title {
  font-weight: 600;
  font-size: 16px;
}

.wall-tabs {
  display: flex;
  align-items: center;
}

.wall-tab-icon {
  margin-right: 4px;
}

.wall-tab-badge {
  margin-left: 6px;
}

/* 内容区 */
.wall-content {
  min-height: 200px;
}

/* 摘要统计 */
.wall-summary {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 24px;
  padding: 12px 0 20px;
  margin-bottom: 8px;
  border-bottom: 1px solid #F0F0F0;
}

.summary-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
}

.summary-count {
  font-size: 24px;
  font-weight: 700;
  line-height: 1;
}

.summary-label {
  font-size: 12px;
  color: #909399;
}

.summary-divider {
  width: 1px;
  height: 28px;
  background: #EBEEF5;
}

.text-gold {
  color: #FFD700;
}

.text-muted {
  color: #C0C4CC;
}

.text-primary {
  color: #4ECDC4;
}

/* 翻转过渡 */
.flip-enter-active {
  transition: all 0.3s ease;
}

.flip-leave-active {
  transition: all 0.2s ease;
}

.flip-enter-from {
  opacity: 0;
  transform: rotateY(30deg);
}

.flip-leave-to {
  opacity: 0;
  transform: rotateY(-30deg);
}
</style>
