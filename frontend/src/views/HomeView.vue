<template>
  <div class="home">
    <el-row :gutter="20">
      <el-col :span="6">
        <StatCard
          title="今日待复习"
          :value="memoryStore.todayReviewCount"
          label="个内容块"
          route="/review"
          buttonText="开始复习"
          buttonType="primary"
          icon="Timer"
        />
      </el-col>
      <el-col :span="6">
        <StatCard
          title="Anki 待复习"
          :value="ankiDueCount"
          label="张卡片"
          route="/anki-review"
          buttonText="翻牌复习"
          buttonType="warning"
          icon="Tickets"
        />
      </el-col>
      <el-col :span="6">
        <StatCard
          title="今日训练"
          :value="todayTrainingCount"
          label="道题目"
          route="/training"
          buttonText="开始训练"
          buttonType="success"
          icon="Edit"
        />
      </el-col>
      <el-col :span="6">
        <StatCard
          title="平均正确率"
          :value="`${profileStore.averageScore}%`"
          label="总体表现"
          route="/profile"
          buttonText="查看画像"
          buttonType="info"
          icon="TrendCharts"
        />
      </el-col>
    </el-row>

    <el-row :gutter="20" class="mt-20">
      <el-col :span="12">
        <ImportModule />
      </el-col>
      <el-col :span="12">
        <LearningStyleCard :profile="profileStore.profile" />
      </el-col>
    </el-row>

    <el-row class="mt-20">
      <el-col :span="24">
        <RecentContentTable :contents="contentStore.contents.slice(0, 5)" :loading="contentStore.loading" />
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useContentStore } from '@/stores/content'
import { useProfileStore } from '@/stores/profile'
import { useMemoryStore } from '@/stores/memory'
import { trainingApi } from '@/api/training'
import { ankiApi } from '@/api/anki'
import StatCard from '@/components/home/StatCard.vue'
import ImportModule from '@/components/home/ImportModule.vue'
import LearningStyleCard from '@/components/home/LearningStyleCard.vue'
import RecentContentTable from '@/components/home/RecentContentTable.vue'

const contentStore = useContentStore()
const profileStore = useProfileStore()
const memoryStore = useMemoryStore()

// 今日训练数量（从后端获取真实数据）
const todayTrainingCount = ref(0)
const ankiDueCount = ref(0)

const fetchTodayCount = async () => {
  try {
    const res = await trainingApi.getTodayCount()
    todayTrainingCount.value = res.count
  } catch (e) {
    todayTrainingCount.value = 0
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
  contentStore.fetchContents()
  profileStore.fetchProfile()
  memoryStore.fetchReviewList()
  fetchTodayCount()
  fetchAnkiDueCount()
})
</script>

<style scoped>
.home {
  padding: 20px;
}

.mt-20 {
  margin-top: 20px;
}
</style>
