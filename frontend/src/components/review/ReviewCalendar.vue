<template>
  <el-card>
    <template #header>
      <div class="card-header">
        <span>复习计划</span>
      </div>
    </template>
    <el-calendar v-model="calendarDate">
      <template #date-cell="{ data }">
        <div class="calendar-cell">
          <span>{{ data.day.split('-').slice(2).join('') }}</span>
          <el-badge v-if="getReviewCount(data.day) > 0" :value="getReviewCount(data.day)" class="review-badge" />
        </div>
      </template>
    </el-calendar>
  </el-card>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import type { ReviewItem } from '@/types'

const props = defineProps<{
  reviews: ReviewItem[]
}>()

const calendarDate = ref(new Date())

const getReviewCount = (day: string) => {
  return props.reviews.filter(item => {
    if (!item.nextReviewAt) return false
    const date = new Date(item.nextReviewAt)
    if (isNaN(date.getTime())) return false
    const reviewDate = date.toISOString().split('T')[0]
    return reviewDate === day
  }).length
}
</script>

<style scoped>
.card-header {
  font-weight: 500;
}

.calendar-cell {
  display: flex;
  flex-direction: column;
  align-items: center;
  height: 100%;
}

.review-badge :deep(.el-badge__content) {
  transform: translateY(-50%) translateX(50%) scale(0.8);
}
</style>
