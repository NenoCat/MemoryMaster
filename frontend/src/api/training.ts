import apiClient, { axiosInstance } from './client'
import type {
  TrainingSession,
  StartTrainingRequest,
  SubmitAnswerRequest,
  SubmitAnswerResponse,
  QuestionGenerationProgress,
} from '@/types'

export const trainingApi = {
  startTraining: (data: StartTrainingRequest): Promise<{ session_id: string; task_id: string; status: string; progress: number; questions: any[] }> => {
    const requestData: any = {
      content_ids: data.contentIds,
      mode: data.mode,
      question_count: data.questionCount,
    }
    if (data.voiceSelections) {
      requestData.voice_selections = data.voiceSelections
    }
    console.log('Training start request:', requestData)
    return apiClient.post('/training/start', requestData)
  },

  getQuestionProgress: (taskId: string): Promise<QuestionGenerationProgress> => {
    return apiClient.get(`/training/task/${taskId}/progress`)
  },

  submitAnswer: (data: SubmitAnswerRequest): Promise<SubmitAnswerResponse> => {
    const requestData = {
      session_id: data.sessionId,
      question_id: data.questionId,
      answer: data.answer,
    }
    return apiClient.post('/training/answer', requestData)
  },

  submitVoiceAnswer: async (sessionId: string, questionId: string, audioBlob: Blob): Promise<SubmitAnswerResponse> => {
    const formData = new FormData()
    formData.append('session_id', sessionId)
    formData.append('question_id', questionId)
    formData.append('audio', audioBlob, 'recording.wav')

    const result = await axiosInstance.post('/training/voice-answer', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
      timeout: 60000,
    })
    return result as unknown as SubmitAnswerResponse
  },

  getSession: (sessionId: string): Promise<TrainingSession> => {
    return apiClient.get(`/training/session/${sessionId}`)
  },

  endSession: (sessionId: string): Promise<void> => {
    return apiClient.post(`/training/session/${sessionId}/end`)
  },

  getTrainingHistory: (): Promise<any[]> => {
    return apiClient.get('/training/history')
  },

  getTodayCount: (): Promise<{ count: number }> => {
    return apiClient.get('/training/today-count')
  },
}
