import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { trainingApi } from '@/api/training'
import { useWebSocket } from '@/composables/useWebSocket'
import type {
  TrainingSession,
  TrainingQuestion,
  StartTrainingRequest,
  SubmitAnswerResponse,
  QuestionGenerationProgress,
} from '@/types'

export const useTrainingStore = defineStore('training', () => {
  const currentSession = ref<TrainingSession | null>(null)
  const currentQuestion = ref<TrainingQuestion | null>(null)
  const loading = ref(false)
  const answerResult = ref<SubmitAnswerResponse | null>(null)

  // 题目生成相关状态
  const currentTaskId = ref<string | null>(null)
  const questionGenerationProgress = ref<QuestionGenerationProgress | null>(null)
  const isGeneratingQuestions = ref(false)

  // WebSocket 实例（每次 startTraining 时重新创建）
  const ws = useWebSocket()
  let unsubscribe: (() => void) | null = null

  const isActive = computed(() => !!currentSession.value)
  const progress = computed(() => {
    if (!currentSession.value || currentSession.value.questions.length === 0) return 0
    return Math.round((currentSession.value.currentQuestionIndex / currentSession.value.questions.length) * 100)
  })
  const currentIndex = computed(() => currentSession.value?.currentQuestionIndex ?? 0)
  const totalQuestions = computed(() => currentSession.value?.questions.length ?? 0)

  // ------------------------------------------------------------------ //
  // WebSocket 驱动的题目生成进度
  // ------------------------------------------------------------------ //

  const startWsTracking = async (taskId: string, _sessionId: string) => {
    isGeneratingQuestions.value = true

    // 清除旧订阅
    if (unsubscribe) {
      unsubscribe()
      unsubscribe = null
    }

    // 订阅消息处理
    unsubscribe = ws.onMessage((msg) => {
      switch (msg.type) {
        case 'connected':
          console.log('[Training WS] 连接成功, task:', msg.task_id)
          break

        case 'progress':
          if (questionGenerationProgress.value) {
            questionGenerationProgress.value = {
              ...questionGenerationProgress.value,
              status: (msg.status || 'generating') as 'pending' | 'generating' | 'completed' | 'failed',
              progress: msg.progress ?? questionGenerationProgress.value.progress,
              generatedCount: msg.generated_count ?? questionGenerationProgress.value.generatedCount,
            }
          }
          break

        case 'completed':
          isGeneratingQuestions.value = false

          if (questionGenerationProgress.value) {
            questionGenerationProgress.value = {
              ...questionGenerationProgress.value,
              status: 'completed',
              progress: 100,
              questions: msg.questions || [],
            }
          }

          // 将题目更新到 session
          if (currentSession.value && msg.questions) {
            currentSession.value.questions = msg.questions.map((q: any) => ({
              id: q.id,
              contentId: q.content_id,
              chunkId: q.chunk_id,
              mode: q.mode,
              type: q.mode,
              question: q.question,
              options: q.options,
              answer: q.answer,
              hints: q.hints || [],
              hint: q.hints?.[0],
            }))
            if (currentSession.value.questions.length > 0) {
              currentQuestion.value = currentSession.value.questions[0]
            }
          }

          // 完成后断开 WebSocket（任务已结束）
          ws.disconnect()
          break

        case 'error':
          isGeneratingQuestions.value = false
          if (questionGenerationProgress.value) {
            questionGenerationProgress.value = {
              ...questionGenerationProgress.value,
              status: 'failed',
            }
          }
          ws.disconnect()
          break
      }
    })

    // 建立 WebSocket 连接
    try {
      await ws.connect(taskId)
    } catch (err) {
      console.error('[Training WS] 连接失败，降级为 HTTP 轮询:', err)
      // 降级为 HTTP 轮询
      startProgressPollingFallback(taskId)
    }
  }

  // HTTP 轮询降级方案
  let pollingTimer: ReturnType<typeof setInterval> | null = null

  const startProgressPollingFallback = (taskId: string) => {
    if (pollingTimer) clearInterval(pollingTimer)
    pollingTimer = setInterval(async () => {
      try {
        const progress = await trainingApi.getQuestionProgress(taskId)
        questionGenerationProgress.value = progress

        if (progress.status === 'completed' || progress.status === 'failed') {
          stopProgressPolling()
          isGeneratingQuestions.value = false

          if (progress.status === 'completed' && currentSession.value) {
            currentSession.value.questions = progress.questions.map((q: any) => ({
              id: q.id,
              contentId: q.content_id,
              chunkId: q.chunk_id,
              mode: q.mode,
              type: q.mode,
              question: q.question,
              options: q.options,
              answer: q.answer,
              hints: q.hints || [],
              hint: q.hints?.[0],
            }))
            currentQuestion.value = currentSession.value.questions[0]
          }
        }
      } catch (error) {
        console.error('获取题目生成进度失败:', error)
        stopProgressPolling()
        isGeneratingQuestions.value = false
      }
    }, 1500)
  }

  const stopProgressPolling = () => {
    if (pollingTimer) {
      clearInterval(pollingTimer)
      pollingTimer = null
    }
  }

  // ------------------------------------------------------------------ //
  // Core actions
  // ------------------------------------------------------------------ //

  const startTraining = async (data: StartTrainingRequest) => {
    loading.value = true
    try {
      const response = await trainingApi.startTraining(data) as any

      currentTaskId.value = response.task_id

      const session: TrainingSession = {
        id: response.session_id,
        mode: data.mode,
        contentIds: data.contentIds || [],
        currentQuestionIndex: 0,
        questions: [],
        answers: [],
        startTime: new Date().toISOString(),
      }
      currentSession.value = session
      currentQuestion.value = null
      answerResult.value = null

      if (response.status === 'completed' && response.questions && response.questions.length > 0) {
        currentSession.value.questions = response.questions.map((q: any) => ({
          id: q.id,
          contentId: q.content_id,
          chunkId: q.chunk_id,
          mode: q.mode,
          type: q.mode,
          question: q.question,
          options: q.options,
          answer: q.answer,
          hints: q.hints || [],
          hint: q.hints?.[0],
        }))
        currentQuestion.value = currentSession.value.questions[0]
        
        questionGenerationProgress.value = {
          taskId: response.task_id || '',
          sessionId: response.session_id,
          status: 'completed',
          progress: 100,
          totalCount: response.questions.length,
          generatedCount: response.questions.length,
          questions: currentSession.value.questions,
        }
        isGeneratingQuestions.value = false
      } else {
        questionGenerationProgress.value = {
          taskId: response.task_id,
          sessionId: response.session_id,
          status: 'pending',
          progress: 0,
          totalCount: data.questionCount || 10,
          generatedCount: 0,
          questions: [],
        }
        startWsTracking(response.task_id, response.session_id)
      }

      return session
    } finally {
      loading.value = false
    }
  }

  const submitAnswer = async (answer: string) => {
    if (!currentSession.value || !currentQuestion.value) return

    loading.value = true
    try {
      const result = await trainingApi.submitAnswer({
        sessionId: currentSession.value.id,
        questionId: currentQuestion.value.id,
        answer,
      }) as any
      // 适配后端返回的字段格式
      answerResult.value = {
        correct: result.correct,
        score: result.score,
        feedback: result.explanation || result.feedback,
        correctAnswer: result.correct_answer,
      }

      if (currentSession.value) {
        currentSession.value.answers.push({
          questionId: currentQuestion.value.id,
          userAnswer: answer,
          score: result.score,
          feedback: result.explanation || result.feedback || '',
          answeredAt: new Date().toISOString(),
        })
      }

      return answerResult.value
    } finally {
      loading.value = false
    }
  }

  const submitVoiceAnswer = async (audioBlob: Blob) => {
    if (!currentSession.value || !currentQuestion.value) return

    loading.value = true
    try {
      const result = await trainingApi.submitVoiceAnswer(
        currentSession.value.id,
        currentQuestion.value.id,
        audioBlob
      ) as any

      answerResult.value = {
        correct: result.correct,
        score: result.score,
        feedback: result.explanation || result.feedback,
        correctAnswer: result.correct_answer,
      }

      if (currentSession.value) {
        currentSession.value.answers.push({
          questionId: currentQuestion.value.id,
          userAnswer: '[语音回答]',
          score: result.score,
          feedback: result.explanation || result.feedback || '',
          answeredAt: new Date().toISOString(),
        })
      }

      return answerResult.value
    } finally {
      loading.value = false
    }
  }

  const nextQuestion = () => {
    if (!currentSession.value) return

    const nextIndex = currentSession.value.currentQuestionIndex + 1
    if (nextIndex < currentSession.value.questions.length) {
      currentSession.value.currentQuestionIndex = nextIndex
      currentQuestion.value = currentSession.value.questions[nextIndex]
      answerResult.value = null
    }
  }

  const endSession = async () => {
    if (currentSession.value) {
      try {
        await trainingApi.endSession(currentSession.value.id)
      } catch (error) {
        console.error('Failed to end session:', error)
      } finally {
        ws.disconnect()
        stopProgressPolling()
        if (unsubscribe) {
          unsubscribe()
          unsubscribe = null
        }
        currentSession.value = null
        currentQuestion.value = null
        answerResult.value = null
        currentTaskId.value = null
        questionGenerationProgress.value = null
        isGeneratingQuestions.value = false
      }
    }
  }

  return {
    currentSession,
    currentQuestion,
    loading,
    answerResult,
    isActive,
    progress,
    currentIndex,
    totalQuestions,
    currentTaskId,
    questionGenerationProgress,
    isGeneratingQuestions,
    // ws 状态暴露
    wsConnected: ws.isConnected,
    wsConnecting: ws.isConnecting,
    startTraining,
    submitAnswer,
    submitVoiceAnswer,
    nextQuestion,
    endSession,
    stopProgressPolling,
  }
})
