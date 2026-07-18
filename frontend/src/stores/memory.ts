import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { memoryApi } from '@/api/memory'
import type { ReviewItem } from '@/types'

export const useMemoryStore = defineStore('memory', () => {
  const reviewList = ref<ReviewItem[]>([])
  const originalReviewList = ref<ReviewItem[]>([])
  const loading = ref(false)

  const todayReviewCount = computed(() => pendingReviews.value.length)
  const pendingReviews = computed(() =>
    reviewList.value.filter(item => {
      if (!item.nextReviewAt) return false
      const date = new Date(item.nextReviewAt)
      if (isNaN(date.getTime())) return false
      return date <= new Date()
    })
  )

  const fetchReviewList = async () => {
    loading.value = true
    try {
      const data = await memoryApi.getReviewList()
      reviewList.value = data || []
      originalReviewList.value = data || []
      return data
    } catch (error) {
      console.error('Failed to fetch review list:', error)
      reviewList.value = []
      originalReviewList.value = []
    } finally {
      loading.value = false
    }
  }

  const scheduleReview = async (chunkId: string, performance: 'good' | 'medium' | 'bad') => {
    await memoryApi.scheduleReview(chunkId, performance)
    reviewList.value = reviewList.value.filter(item => item.chunkId !== chunkId)
  }

  const sessionActive = ref(false)
  const sessionQueue = ref<ReviewItem[]>([])
  const sessionCompleted = ref(0)
  const sessionTotal = ref(0)

  const currentReviewItem = computed(() => sessionQueue.value[0] || null)
  const sessionProgress = computed(() => {
    if (sessionTotal.value === 0) return 0
    return Math.round((sessionCompleted.value / sessionTotal.value) * 100)
  })

  const startSession = () => {
    sessionQueue.value = [...pendingReviews.value]
    sessionTotal.value = sessionQueue.value.length
    sessionCompleted.value = 0
    sessionActive.value = true
  }

  const completeCurrentItem = async (performance: 'good' | 'medium' | 'bad') => {
    const item = sessionQueue.value[0]
    if (!item) return

    await memoryApi.scheduleReview(item.chunkId, performance)
    reviewList.value = reviewList.value.filter(r => r.chunkId !== item.chunkId)
    sessionQueue.value.shift()
    sessionCompleted.value++

    if (sessionQueue.value.length === 0) {
      sessionActive.value = false
    }
  }

  const exitSession = () => {
    sessionActive.value = false
    sessionQueue.value = []
    sessionCompleted.value = 0
    sessionTotal.value = 0
  }

  return {
    reviewList,
    originalReviewList,
    loading,
    todayReviewCount,
    pendingReviews,
    fetchReviewList,
    scheduleReview,
    sessionActive,
    sessionQueue,
    sessionCompleted,
    sessionTotal,
    currentReviewItem,
    sessionProgress,
    startSession,
    completeCurrentItem,
    exitSession,
  }
})
