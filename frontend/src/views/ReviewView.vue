<template>
  <div class="review-view">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>今日复习</span>
          <el-tag v-if="!memoryStore.sessionActive" type="warning" size="large">
            待复习: {{ memoryStore.pendingReviews.length }} 个
          </el-tag>
          <el-tag v-else type="success" size="large">
            已复习: {{ memoryStore.sessionCompleted }} / {{ memoryStore.sessionTotal }}
          </el-tag>
        </div>
      </template>

      <el-tabs v-model="activeTab" @tab-change="handleTabChange">
        <el-tab-pane label="遗忘曲线复习" name="curve">
          <ReviewSessionCard
            :session-active="memoryStore.sessionActive"
            :current-item="memoryStore.currentReviewItem"
            :completed="memoryStore.sessionCompleted"
            :total="memoryStore.sessionTotal"
            :progress="memoryStore.sessionProgress"
            :pending-count="memoryStore.pendingReviews.length"
            @start="startSession"
            @rate="handleRate"
            @exit="exitSession"
          />
        </el-tab-pane>
        <el-tab-pane label="Anki 闪卡复习" name="anki">
          <div class="anki-tab-content">
            <div class="anki-tab-header">
              <span>待复习 Anki 卡片: {{ ankiDueCount }} 张</span>
              <el-button type="primary" @click="$router.push('/anki-review')">
                开始翻牌复习
              </el-button>
            </div>
            <el-empty v-if="ankiDueCount === 0" description="暂无待复习的 Anki 卡片" :image-size="60" />
          </div>
        </el-tab-pane>
      </el-tabs>
    </el-card>

    <ReviewCalendar v-if="!memoryStore.sessionActive" :reviews="memoryStore.originalReviewList" class="mt-20" />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { useMemoryStore } from '@/stores/memory'
import { ankiApi } from '@/api/anki'
import ReviewSessionCard from '@/components/review/ReviewSessionCard.vue'
import ReviewCalendar from '@/components/review/ReviewCalendar.vue'

const memoryStore = useMemoryStore()
const activeTab = ref('curve')
const ankiDueCount = ref(0)

const startSession = () => {
  if (memoryStore.pendingReviews.length === 0) {
    ElMessage.warning('暂无待复习内容')
    return
  }
  memoryStore.startSession()
}

const handleRate = async (performance: 'good' | 'medium' | 'bad') => {
  try {
    await memoryStore.completeCurrentItem(performance)
    const msgMap = {
      good: '记忆清晰！下次复习间隔已延长',
      medium: '继续加油！按计划复习',
      bad: '需要加强！下次复习间隔已缩短',
    }
    ElMessage.success(msgMap[performance])
  } catch (e) {
    ElMessage.error('评分提交失败，请重试')
  }
}

const exitSession = () => {
  memoryStore.exitSession()
}

const handleTabChange = () => {
  if (memoryStore.sessionActive) {
    memoryStore.exitSession()
  }
}

const fetchAnkiDueCount = async () => {
  try {
    const res = await ankiApi.getDueCount()
    ankiDueCount.value = res.count
  } catch (e) {
    ankiDueCount.value = 0
  }
}

onMounted(() => {
  memoryStore.fetchReviewList()
  fetchAnkiDueCount()
})
</script>

<style scoped>
.review-view {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.mt-20 {
  margin-top: 20px;
}

.anki-tab-content {
  padding: 20px 0;
}

.anki-tab-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  font-size: 14px;
  color: #606266;
}
</style>
