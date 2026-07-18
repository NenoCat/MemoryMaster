<template>
  <div class="profile-view">
    <el-row :gutter="20">
      <el-col :span="8">
        <ProfileOverview :profile="profileStore.profile" />
      </el-col>

      <el-col :span="16">
        <StatsChart v-model:period="statsPeriod" :loading="profileStore.loading" />
      </el-col>
    </el-row>

    <el-row class="mt-20" :gutter="20">
      <el-col :span="12">
        <KnowledgeMap :knowledge-mastery="profileStore.knowledgeMastery" />
      </el-col>
      <el-col :span="12">
        <WeakPoints :weak-points="profileStore.weakPointDetails" />
      </el-col>
    </el-row>

    <el-row class="mt-20">
      <el-col :span="24">
        <AchievementBadgeWall />
      </el-col>
    </el-row>

    <el-row class="mt-20">
      <el-col :span="24">
        <SuggestionsTimeline :suggestions="suggestions" />
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useProfileStore } from '@/stores/profile'
import ProfileOverview from '@/components/profile/ProfileOverview.vue'
import StatsChart from '@/components/profile/StatsChart.vue'
import KnowledgeMap from '@/components/profile/KnowledgeMap.vue'
import WeakPoints from '@/components/profile/WeakPoints.vue'
import AchievementBadgeWall from '@/components/profile/AchievementBadgeWall.vue'
import SuggestionsTimeline from '@/components/profile/SuggestionsTimeline.vue'

const profileStore = useProfileStore()
const statsPeriod = ref('daily')

const suggestions = computed(() => {
  const baseSuggestions = [
    {
      title: '记忆技巧',
      content: '建议使用联想记忆法，将新知识与已有知识建立联系',
      type: 'primary' as const,
      icon: 'Lightning',
    },
    {
      title: '复习策略',
      content: '根据艾宾浩斯遗忘曲线，建议在1天、2天、4天、7天后进行复习',
      type: 'success' as const,
      icon: 'Timer',
    },
    {
      title: '训练建议',
      content: '每天保持15-30分钟的训练时间，效果更佳',
      type: 'warning' as const,
      icon: 'Edit',
    },
  ]

  if (profileStore.weakPointDetails.length > 0) {
    const weakNames = profileStore.weakPointDetails
      .slice(0, 3)
      .map(w => w.contentTitle || w.chunkId.slice(0, 8))
      .join('、')
    baseSuggestions.unshift({
      title: '重点关注',
      content: `你在 ${weakNames} 等知识点上需要加强`,
      type: 'warning' as const,
      icon: 'Warning',
    })
  }

  return baseSuggestions
})

onMounted(async () => {
  await Promise.all([
    profileStore.fetchProfile(),
    profileStore.fetchStats(),
    profileStore.fetchKnowledgeMastery(),
    profileStore.fetchWeakPoints(),
    profileStore.fetchMemoryEvents({ limit: 50 }),
  ])
})
</script>

<style scoped>
.profile-view {
  padding: 20px;
}

.mt-20 {
  margin-top: 20px;
}
</style>
