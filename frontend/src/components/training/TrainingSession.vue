<template>
  <el-card class="training-session">
    <template #header>
      <div class="session-header">
        <el-button text @click="$emit('goBack')" class="back-button">
          <el-icon><ArrowLeft /></el-icon>
          返回选择
        </el-button>
        <el-progress :percentage="progress" style="width: 200px" />
        <span>{{ currentIndex + 1 }} / {{ totalQuestions }}</span>
      </div>
    </template>

    <!-- 题目生成进度展示 -->
    <div v-if="isGenerating" class="generation-progress">
      <el-result
        icon="info"
        title="正在生成训练题目"
        :sub-title="`已生成 ${generationProgress?.generatedCount || 0} / ${generationProgress?.totalCount || 0} 道题目`"
      >
        <template #extra>
          <el-progress
            :percentage="generationProgress?.progress || 0"
            :stroke-width="20"
            :text-inside="true"
            status="success"
            style="width: 400px; margin: 0 auto;"
          />
          <p class="generation-hint">AI 正在根据您选择的内容生成个性化训练题目，请稍候...</p>
        </template>
      </el-result>
    </div>

    <div v-else-if="generationProgress?.status === 'failed'" class="generation-error">
      <el-result
        icon="error"
        title="题目生成失败"
        :sub-title="generationProgress?.errorMessage || '未知错误'"
      >
        <template #extra>
          <el-button type="primary" @click="$emit('goBack')">返回重试</el-button>
        </template>
      </el-result>
    </div>

    <div class="question-area" v-else-if="question">
      <div class="question-type">
        <el-tag>{{ questionTypeText }}</el-tag>
      </div>

      <div class="question-content">
        <h3 v-if="question.type !== 'voice'">{{ question.question }}</h3>
        <div v-else class="voice-content-display">
          <el-alert
            title="请背诵以下内容"
            type="info"
            :closable="false"
            style="margin-bottom: 16px;"
          />
          <div class="content-text" :class="{ blurred: !showContent }">
            {{ showContent ? question.question : '内容已隐藏，请凭记忆背诵' }}
          </div>
          <div class="content-toggle">
            <el-button
              :type="showContent ? 'warning' : 'primary'"
              size="small"
              @click="showContent = !showContent"
            >
              <el-icon class="toggle-icon">
                <View v-if="!showContent" />
                <Hide v-else />
              </el-icon>
              {{ showContent ? '隐藏内容' : '显示内容' }}
            </el-button>
          </div>
        </div>
      </div>

      <div class="answer-area" v-if="!answerResult">
        <template v-if="question.type === 'choice'">
          <el-radio-group v-model="localAnswer" class="choice-group">
            <el-radio
              v-for="(option, index) in question.options"
              :key="index"
              :value="option"
              border
            >
              {{ option }}
            </el-radio>
          </el-radio-group>
        </template>

        <!-- 语音背诵 -->
        <template v-else-if="question.type === 'voice'">
          <div class="voice-area">
            <div class="voice-instruction">
              <el-icon size="20"><Microphone /></el-icon>
              <span>请先阅读并理解上方内容，然后点击下方按钮开始录音背诵</span>
            </div>

            <div class="recording-controls">
              <el-button
                v-if="!isRecording && !recordedBlob"
                type="danger"
                size="large"
                circle
                @click="startRecording"
              >
                <el-icon size="24"><Microphone /></el-icon>
              </el-button>

              <div v-else-if="isRecording" class="recording-active">
                <el-button
                  type="info"
                  size="large"
                  circle
                  @click="stopRecording"
                >
                  <el-icon size="24"><VideoPause /></el-icon>
                </el-button>
                <div class="recording-wave">
                  <span
                    v-for="i in 5"
                    :key="i"
                    class="wave-bar"
                    :style="{ animationDelay: `${i * 0.1}s` }"
                  />
                </div>
                <span class="recording-time">{{ recordingTime }}s</span>
                <el-tag type="danger" effect="dark">录音中</el-tag>
                <div v-if="realtimeTranscript" class="realtime-transcript">
                  <el-card shadow="never" class="transcript-card">
                    <template #header>
                      <span class="transcript-header">实时转写</span>
                    </template>
                    <div class="transcript-text">{{ realtimeTranscript }}</div>
                  </el-card>
                </div>
              </div>

              <div v-else-if="recordedBlob" class="recorded-preview">
                <audio :src="recordedAudioUrl" controls class="audio-player" />
                <div class="recorded-actions">
                  <el-button type="primary" @click="submitVoice" :loading="loading">
                    提交语音答案
                  </el-button>
                  <el-button @click="resetRecording">
                    重新录制
                  </el-button>
                </div>
              </div>
            </div>

            <div v-if="voiceError" class="voice-error">
              <el-alert :title="voiceError" type="error" :closable="false" />
            </div>
          </div>
        </template>

        <template v-else>
          <el-input
            v-model="localAnswer"
            type="textarea"
            :rows="4"
            placeholder="请输入你的答案"
          />
        </template>

        <div class="hint" v-if="question.hint && question.type !== 'voice'">
          <el-alert :title="`提示: ${question.hint}`" type="info" :closable="false" />
        </div>

        <el-button
          v-if="question.type !== 'voice'"
          type="primary"
          size="large"
          @click="submit"
          :disabled="!localAnswer"
        >
          提交答案
        </el-button>
      </div>

      <div class="result-area" v-else>
        <el-result
          :icon="answerResult.correct ? 'success' : 'warning'"
          :title="answerResult.correct ? '回答正确' : '回答错误'"
          :sub-title="`得分: ${answerResult.score}分`"
        >
          <template #extra>
            <div class="feedback">
              <p>{{ answerResult.feedback }}</p>
              <p v-if="!answerResult.correct" class="correct-answer">
                正确答案: {{ answerResult.correctAnswer }}
              </p>
            </div>
            <el-button type="primary" @click="next">
              {{ isLastQuestion ? '结束训练' : '下一题' }}
            </el-button>
          </template>
        </el-result>
      </div>
    </div>
  </el-card>
</template>

<script setup lang="ts">
import { ref, computed, watch, onBeforeUnmount } from 'vue'
import { Microphone, VideoPause, View, Hide, ArrowLeft } from '@element-plus/icons-vue'
import type { TrainingQuestion, SubmitAnswerResponse, QuestionGenerationProgress } from '@/types'

const props = defineProps<{
  progress: number
  currentIndex: number
  totalQuestions: number
  isGenerating: boolean
  generationProgress: QuestionGenerationProgress | null
  question: TrainingQuestion | null
  answerResult: SubmitAnswerResponse | null
  loading: boolean
}>()

const emit = defineEmits<{
  submitAnswer: [answer: string]
  submitVoiceAnswer: [audioBlob: Blob]
  nextQuestion: []
  goBack: []
}>()

const localAnswer = ref('')
const showContent = ref(true)

// 语音录制相关
const isRecording = ref(false)
const recordedBlob = ref<Blob | null>(null)
const recordedAudioUrl = ref('')
const recordingTime = ref(0)
const voiceError = ref('')
const realtimeTranscript = ref('')

let mediaRecorder: MediaRecorder | null = null
let recordingTimer: ReturnType<typeof setInterval> | null = null
let audioChunks: Blob[] = []
let speechRecognition: any = null

watch(() => props.question, () => {
  localAnswer.value = ''
  showContent.value = true
  resetRecording()
})

onBeforeUnmount(() => {
  if (mediaRecorder && mediaRecorder.state !== 'inactive') {
    mediaRecorder.stop()
  }
  if (recordingTimer) {
    clearInterval(recordingTimer)
  }
  if (recordedAudioUrl.value) {
    URL.revokeObjectURL(recordedAudioUrl.value)
  }
  if (speechRecognition) {
    speechRecognition.stop()
    speechRecognition = null
  }
})

const questionTypeText = computed(() => {
  const typeMap: Record<string, string> = {
    fill_blank: '填空题',
    choice: '选择题',
    wrong_book: '错题重练',
    voice: '语音题',
  }
  return typeMap[props.question?.type || ''] || '题目'
})

const isLastQuestion = computed(() => {
  return props.currentIndex >= props.totalQuestions - 1
})

const submit = () => {
  if (!localAnswer.value) return
  emit('submitAnswer', localAnswer.value)
}

const next = () => {
  emit('nextQuestion')
}

// 开始录音
const startRecording = async () => {
  voiceError.value = ''
  realtimeTranscript.value = ''
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
    
    // 检测支持的音频格式
    const mimeTypes = [
      'audio/webm;codecs=opus',
      'audio/webm',
      'audio/ogg;codecs=opus',
      'audio/mp4',
    ]
    let selectedMimeType = ''
    for (const mimeType of mimeTypes) {
      if (MediaRecorder.isTypeSupported(mimeType)) {
        selectedMimeType = mimeType
        break
      }
    }
    
    if (!selectedMimeType) {
      voiceError.value = '浏览器不支持录音功能'
      return
    }
    
    mediaRecorder = new MediaRecorder(stream, { mimeType: selectedMimeType })
    audioChunks = []

    mediaRecorder.ondataavailable = (event) => {
      if (event.data.size > 0) {
        audioChunks.push(event.data)
      }
    }

    mediaRecorder.onstop = () => {
      const blob = new Blob(audioChunks, { type: selectedMimeType })
      recordedBlob.value = blob
      recordedAudioUrl.value = URL.createObjectURL(blob)

      // 停止所有音轨
      stream.getTracks().forEach(track => track.stop())
    }

    mediaRecorder.start()
    isRecording.value = true
    recordingTime.value = 0

    recordingTimer = setInterval(() => {
      recordingTime.value++
    }, 1000)
    
    // 启动实时语音识别
    startRealtimeTranscription()
  } catch (err: any) {
    voiceError.value = `无法访问麦克风: ${err.message || '请检查浏览器权限设置'}`
  }
}

// 启动实时语音转写
const startRealtimeTranscription = () => {
  const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition
  
  if (!SpeechRecognition) {
    console.warn('浏览器不支持 Web Speech API，无法实时转写')
    return
  }
  
  speechRecognition = new SpeechRecognition()
  speechRecognition.continuous = true
  speechRecognition.interimResults = true
  speechRecognition.lang = 'zh-CN'
  
  speechRecognition.onresult = (event: any) => {
    let transcript = ''
    for (let i = 0; i < event.results.length; i++) {
      transcript += event.results[i][0].transcript
    }
    realtimeTranscript.value = transcript
  }
  
  speechRecognition.onerror = (event: any) => {
    console.warn('语音识别错误:', event.error)
  }
  
  speechRecognition.onend = () => {
    // 如果还在录音状态，重新启动识别（保持连续识别）
    if (isRecording.value && speechRecognition) {
      try {
        speechRecognition.start()
      } catch (e) {
        // 忽略重复启动错误
      }
    }
  }
  
  try {
    speechRecognition.start()
  } catch (e: any) {
    console.warn('启动语音识别失败:', e.message)
  }
}

// 停止录音
const stopRecording = () => {
  if (mediaRecorder && mediaRecorder.state !== 'inactive') {
    mediaRecorder.stop()
  }
  if (recordingTimer) {
    clearInterval(recordingTimer)
    recordingTimer = null
  }
  if (speechRecognition) {
    speechRecognition.stop()
    speechRecognition = null
  }
  isRecording.value = false
}

// 重新录制
const resetRecording = () => {
  if (recordedAudioUrl.value) {
    URL.revokeObjectURL(recordedAudioUrl.value)
  }
  recordedBlob.value = null
  recordedAudioUrl.value = ''
  recordingTime.value = 0
  voiceError.value = ''
  isRecording.value = false
  audioChunks = []
  realtimeTranscript.value = ''
  if (speechRecognition) {
    speechRecognition.stop()
    speechRecognition = null
  }
}

// 提交语音答案
const submitVoice = () => {
  if (!recordedBlob.value) return
  emit('submitVoiceAnswer', recordedBlob.value)
}
</script>

<style scoped>
.session-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.back-button {
  font-size: 14px;
  color: #606266;
  padding: 4px 8px;
}

.back-button:hover {
  color: #409EFF;
}

.training-session {
  min-height: 500px;
}

.question-area {
  padding: 20px;
}

.question-type {
  margin-bottom: 20px;
}

.question-content {
  margin-bottom: 30px;
  padding: 20px;
  background-color: #f5f7fa;
  border-radius: 8px;
}

.voice-content-display {
  padding: 10px;
}

.content-text {
  font-size: 16px;
  line-height: 1.8;
  color: #303133;
  padding: 16px;
  background-color: #fff;
  border-radius: 8px;
  border: 1px solid #e4e7ed;
  white-space: pre-wrap;
  word-break: break-word;
  transition: all 0.3s ease;
}

.content-text.blurred {
  color: #909399;
  background-color: #f5f7fa;
  text-align: center;
  font-style: italic;
}

.content-toggle {
  margin-top: 12px;
  display: flex;
  justify-content: center;
}

.toggle-icon {
  margin-right: 4px;
}

.answer-area {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.choice-group {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.choice-group :deep(.el-radio) {
  margin-right: 0;
  height: auto;
  padding: 15px;
}

.hint {
  margin: 10px 0;
}

.result-area {
  padding: 20px;
}

.feedback {
  margin-bottom: 20px;
}

.generation-hint {
  margin-top: 15px;
  color: #909399;
  font-size: 14px;
}

/* 语音录制区域 */
.voice-area {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 20px;
  padding: 20px;
  background-color: #fdf2f2;
  border-radius: 12px;
  border: 1px dashed #f56c6c;
}

.voice-instruction {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #606266;
  font-size: 14px;
}

.recording-controls {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;
}

.recording-active {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
}

.recording-wave {
  display: flex;
  align-items: center;
  gap: 4px;
  height: 30px;
}

.wave-bar {
  width: 4px;
  height: 100%;
  background-color: #f56c6c;
  border-radius: 2px;
  animation: wave 1s ease-in-out infinite;
}

@keyframes wave {
  0%, 100% { height: 20%; }
  50% { height: 100%; }
}

.recording-time {
  font-size: 18px;
  font-weight: bold;
  color: #f56c6c;
}

.recorded-preview {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;
}

.audio-player {
  width: 300px;
  max-width: 100%;
}

.recorded-actions {
  display: flex;
  gap: 12px;
}

.voice-error {
  width: 100%;
}

.realtime-transcript {
  width: 100%;
  max-width: 400px;
  margin-top: 12px;
}

.transcript-card {
  background-color: #f0f9eb;
}

.transcript-card :deep(.el-card__header) {
  padding: 8px 12px;
  border-bottom: 1px solid #e1f3d8;
}

.transcript-card :deep(.el-card__body) {
  padding: 12px;
}

.transcript-header {
  font-size: 12px;
  color: #67c23a;
  font-weight: 500;
}

.transcript-text {
  font-size: 14px;
  line-height: 1.6;
  color: #303133;
  min-height: 40px;
  white-space: pre-wrap;
  word-break: break-word;
}
</style>
