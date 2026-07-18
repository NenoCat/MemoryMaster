import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { profileApi } from '@/api/profile'
import type { UserProfile, LearningStats, MemoryEvent, KnowledgeMastery, WeakPointDetail, BadgeStatus, BadgeTier, WeaknessItem } from '@/types'
import { BADGE_DEFINITIONS } from '@/constants/badges'

const defaultProfile: UserProfile = {
  userId: '',
  learningStyle: 'mixed',
  memorySpeed: 'medium',
  memoryRetention: 'medium',
  stability: 'medium',
  trend: 'stable',
  weakPoints: [],
  strengths: [],
  totalStudyTime: 0,
  totalQuestions: 0,
  averageScore: 0,
}

export const useProfileStore = defineStore('profile', () => {
  const profile = ref<UserProfile | null>(null)
  const stats = ref<LearningStats | null>(null)
  const loading = ref(false)

  const memoryEvents = ref<MemoryEvent[]>([])
  const knowledgeMastery = ref<KnowledgeMastery[]>([])
  const weakPointDetails = ref<WeakPointDetail[]>([])

  const learningStyle = computed(() => profile.value?.learningStyle ?? 'mixed')
  const memorySpeed = computed(() => profile.value?.memorySpeed ?? 'medium')
  const averageScore = computed(() => profile.value?.averageScore ?? 0)
  const weakPoints = computed(() => profile.value?.weakPoints ?? [])
  const strengths = computed(() => profile.value?.strengths ?? [])

  const masteredCount = computed(() => knowledgeMastery.value.filter(m => m.isMastered).length)
  const weakCount = computed(() => knowledgeMastery.value.filter(m => m.isWeakPoint).length)
  const learningCount = computed(() => {
    const total = knowledgeMastery.value.length
    return total - masteredCount.value - weakCount.value
  })

  const longTermEvents = computed(() => memoryEvents.value.filter(e => e.memoryType === 'long_term'))
  const milestoneEvents = computed(() =>
    memoryEvents.value.filter(e =>
      ['streak_correct', 'first_mastery', 'difficulty_breakthrough', 'speed_milestone'].includes(e.eventType)
    )
  )

  // ============== 成就勋章墙 ==============

  const badgeStatuses = computed<BadgeStatus[]>(() => {
    return BADGE_DEFINITIONS.map(def => {
      const relatedEvents = memoryEvents.value.filter(
        e => def.eventTypes.includes(e.eventType)
      )
      const count = relatedEvents.length

      let currentTier: BadgeTier = 'none'
      let nextTier: BadgeTier | null = null
      let progress = 0

      for (let i = def.tiers.length - 1; i >= 0; i--) {
        if (count >= def.tiers[i].threshold) {
          currentTier = def.tiers[i].tier
          nextTier = i < def.tiers.length - 1 ? def.tiers[i + 1].tier : null
          if (nextTier) {
            const prevThreshold = def.tiers[i].threshold
            const nextThreshold = def.tiers[i + 1].threshold
            progress = ((count - prevThreshold) / (nextThreshold - prevThreshold)) * 100
          } else {
            progress = 100
          }
          break
        }
      }

      if (currentTier === 'none' && def.tiers.length > 0) {
        nextTier = def.tiers[0].tier
        progress = def.tiers[0].threshold > 0
          ? Math.min((count / def.tiers[0].threshold) * 100, 100)
          : 0
      }

      const latestEvents = relatedEvents.slice(-3).reverse()

      return {
        definition: def,
        currentTier,
        currentCount: count,
        nextTier,
        progress: Math.min(Math.round(progress), 100),
        latestEvents,
      }
    })
  })

  const weaknessItems = computed<WeaknessItem[]>(() => {
    const items: WeaknessItem[] = []

    // 1. 记忆衰退预警
    const decayedEvents = memoryEvents.value.filter(e => e.eventType === 'retention_decayed')
    const decayedCount = decayedEvents.length
    if (decayedCount > 0) {
      const severity = decayedCount >= 5 ? 'high' : decayedCount >= 3 ? 'medium' : 'low'
      items.push({
        title: '记忆衰退预警',
        description: `已有 ${decayedCount} 次记忆衰退记录，部分知识点需要重新巩固`,
        severity,
        icon: 'WarningFilled',
        relatedEventType: 'retention_decayed',
        suggestion: '建议及时复习出现衰退的知识点，加深记忆印象',
        actionLabel: '去复习',
      })
    }

    // 2. 连续答错提醒
    const wrongStreakEvents = memoryEvents.value.filter(e => e.eventType === 'streak_wrong')
    const wrongStreakCount = wrongStreakEvents.length
    if (wrongStreakCount > 0) {
      const severity = wrongStreakCount >= 5 ? 'high' : wrongStreakCount >= 3 ? 'medium' : 'low'
      items.push({
        title: '连续答错提醒',
        description: `出现 ${wrongStreakCount} 次连续答错，部分内容需要加强理解`,
        severity,
        icon: 'CircleCloseFilled',
        relatedEventType: 'streak_wrong',
        suggestion: '建议重新学习相关内容，从基础开始逐步掌握',
        actionLabel: '开始训练',
      })
    }

    // 3. 知识薄弱点
    const weakPointCount = weakPointDetails.value.length
    if (weakPointCount > 0) {
      const highSeverityCount = weakPointDetails.value.filter(w => w.masteryLevel < 30).length
      const severity = highSeverityCount >= 3 ? 'high' : weakPointCount >= 3 ? 'medium' : 'low'
      items.push({
        title: '知识薄弱点',
        description: `有 ${weakPointCount} 个知识点掌握度较低，需要重点突破`,
        severity,
        icon: 'DocumentDelete',
        relatedEventType: 'weak_point',
        suggestion: '建议针对薄弱知识点进行专项训练，每天重点攻克1-2个',
        actionLabel: '专项训练',
      })
    }

    // 4. 训练频率不足
    const sessionEvents = memoryEvents.value.filter(e => e.eventType === 'session_summary')
    if (sessionEvents.length > 0 && sessionEvents.length < 5) {
      items.push({
        title: '训练频率提升',
        description: '目前训练次数较少，增加训练频率有助于记忆巩固',
        severity: 'low',
        icon: 'AlarmClock',
        relatedEventType: 'session_summary',
        suggestion: '建议每天保持15-30分钟的训练，养成学习习惯',
        actionLabel: '开始训练',
      })
    }

    // 5. 模式单一
    const modePrefEvents = memoryEvents.value.filter(e => e.eventType === 'mode_preference')
    if (modePrefEvents.length > 0) {
      const lastPref = modePrefEvents[modePrefEvents.length - 1]
      const ratio = lastPref.data?.ratio ?? 0
      if (ratio > 0.6) {
        const severity = ratio > 0.8 ? 'high' : 'medium'
        const modeName: Record<string, string> = {
          fill_blank: '填空模式',
          choice: '选择题模式',
          wrong_book: '错题本模式',
          voice: '语音模式',
        }
        const dominantMode = modeName[lastPref.data?.dominant_mode] || lastPref.data?.dominant_mode
        items.push({
          title: '训练模式单一',
          description: `过度依赖${dominantMode}（占比${Math.round(ratio * 100)}%），建议尝试多种模式`,
          severity,
          icon: 'SwitchButton',
          relatedEventType: 'mode_preference',
          suggestion: '不同训练模式有助于从不同角度巩固记忆，建议交替使用多种模式',
          actionLabel: '切换模式',
        })
      }
    }

    // 按严重程度排序: high > medium > low
    const severityOrder: Record<string, number> = { high: 0, medium: 1, low: 2 }
    items.sort((a, b) => severityOrder[a.severity] - severityOrder[b.severity])

    return items
  })

  const fetchProfile = async () => {
    loading.value = true
    try {
      const data = await profileApi.getProfile()
      profile.value = data
      return data
    } catch (error) {
      console.error('Failed to fetch profile:', error)
      profile.value = { ...defaultProfile }
    } finally {
      loading.value = false
    }
  }

  const fetchStats = async () => {
    loading.value = true
    try {
      const data = await profileApi.getStats()
      stats.value = data
      return data
    } catch (error) {
      console.error('Failed to fetch stats:', error)
      stats.value = null
    } finally {
      loading.value = false
    }
  }

  const fetchMemoryEvents = async (params?: { memory_type?: string; event_type?: string; limit?: number }) => {
    try {
      const data = await profileApi.getMemoryEvents(params)
      memoryEvents.value = data.events
      return data
    } catch (error) {
      console.error('Failed to fetch memory events:', error)
      memoryEvents.value = []
    }
  }

  const fetchKnowledgeMastery = async () => {
    try {
      const data = await profileApi.getKnowledgeMastery()
      knowledgeMastery.value = data.items
      return data
    } catch (error) {
      console.error('Failed to fetch knowledge mastery:', error)
      knowledgeMastery.value = []
    }
  }

  const fetchWeakPoints = async () => {
    try {
      const data = await profileApi.getWeakPoints()
      weakPointDetails.value = data.items
      return data
    } catch (error) {
      console.error('Failed to fetch weak points:', error)
      weakPointDetails.value = []
    }
  }

  return {
    profile,
    stats,
    loading,
    memoryEvents,
    knowledgeMastery,
    weakPointDetails,
    learningStyle,
    memorySpeed,
    averageScore,
    weakPoints,
    strengths,
    masteredCount,
    weakCount,
    learningCount,
    longTermEvents,
    milestoneEvents,
    badgeStatuses,
    weaknessItems,
    fetchProfile,
    fetchStats,
    fetchMemoryEvents,
    fetchKnowledgeMastery,
    fetchWeakPoints,
  }
})
