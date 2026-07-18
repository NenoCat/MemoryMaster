<template>
  <div class="badge-grid">
    <div v-if="badges.length > 0" class="badge-grid-container">
      <BadgeCard
        v-for="badge in badges"
        :key="badge.definition.id"
        :badge="badge"
        @click="$emit('badgeClick', badge)"
      />
    </div>
    <el-empty v-else description="暂无成就数据，开始训练即可解锁勋章" :image-size="80" />
  </div>
</template>

<script setup lang="ts">
import type { BadgeStatus } from '@/types'
import BadgeCard from './BadgeCard.vue'

defineProps<{
  badges: BadgeStatus[]
}>()

defineEmits<{
  badgeClick: [badge: BadgeStatus]
}>()
</script>

<style scoped>
.badge-grid-container {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(130px, 1fr));
  gap: 16px;
  justify-items: center;
  padding: 8px 0;
}
</style>
