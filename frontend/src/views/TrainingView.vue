<template>
  <div class="training-view">
    <template v-if="!trainingStore.isActive">
      <el-card>
        <template #header>
          <div class="card-header">
            <span>选择训练模式</span>
          </div>
        </template>

        <ModeSelector
          :selected-mode="selectedMode"
          :training-modes="trainingModes"
          @select="selectMode"
        />

        <el-divider />

        <TrainingOptions
          v-if="selectedMode !== 'wrong_book'"
          :options="trainingOptions"
          :selected-content-count="selectedMode === 'voice' ? selectedVoiceItems.length : selectedContentIds.length"
          @open-content-dialog="openContentDialog"
        />

        <div v-else class="wrong-book-options">
          <h4>训练选项</h4>
          <el-form label-width="100px">
            <el-form-item label="题目数量">
              <el-slider v-model="trainingOptions.questionCount" :min="1" :max="50" :step="5" show-stops />
            </el-form-item>
          </el-form>
        </div>

        <div class="start-action">
          <el-button type="primary" size="large" @click="startTraining" :loading="trainingStore.loading">
            <el-icon><VideoPlay /></el-icon>
            开始训练
          </el-button>
        </div>
      </el-card>

      <ContentSelectorDialog
        v-model="contentDialogVisible"
        :contents="contentStore.contents"
        :loading="contentStore.loading"
        @confirm="handleContentSelection"
      />

      <VoiceContentSelectorDialog
        v-model="voiceDialogVisible"
        :contents="contentStore.contents"
        :loading="contentStore.loading"
        @confirm="handleVoiceSelection"
      />
    </template>

    <template v-else>
      <TrainingSession
        :progress="trainingStore.progress"
        :current-index="trainingStore.currentIndex"
        :total-questions="trainingStore.totalQuestions"
        :is-generating="trainingStore.isGeneratingQuestions"
        :generation-progress="trainingStore.questionGenerationProgress"
        :question="trainingStore.currentQuestion"
        :answer-result="trainingStore.answerResult"
        :loading="trainingStore.loading"
        @submit-answer="submitAnswer"
        @submit-voice-answer="submitVoiceAnswer"
        @next-question="nextQuestion"
        @go-back="goBack"
      />
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useTrainingStore } from '@/stores/training'
import { useContentStore } from '@/stores/content'
import { ElMessage } from 'element-plus'
import ModeSelector from '@/components/training/ModeSelector.vue'
import TrainingOptions from '@/components/training/TrainingOptions.vue'
import ContentSelectorDialog from '@/components/training/ContentSelectorDialog.vue'
import VoiceContentSelectorDialog from '@/components/training/VoiceContentSelectorDialog.vue'
import TrainingSession from '@/components/training/TrainingSession.vue'

const router = useRouter()
const trainingStore = useTrainingStore()
const contentStore = useContentStore()

const selectedMode = ref<'fill_blank' | 'choice' | 'wrong_book' | 'voice'>('fill_blank')
const contentDialogVisible = ref(false)
const voiceDialogVisible = ref(false)
const selectedContentIds = ref<string[]>([])
const selectedVoiceItems = ref<any[]>([])

const trainingOptions = ref({
  source: 'all',
  questionCount: 10,
})

onMounted(() => {
  contentStore.fetchContents()
})

const trainingModes = [
  {
    value: 'fill_blank' as const,
    label: '填空模式',
    description: '挖空关键词，补全内容，适合初期记忆',
    icon: 'EditPen',
    color: '#409EFF',
    tag: '推荐新手',
    tagType: 'success' as const,
  },
  {
    value: 'choice' as const,
    label: '选择模式',
    description: '给出选项，选择正确答案，适合巩固记忆',
    icon: 'CircleCheck',
    color: '#67C23A',
    tag: '轻松练习',
    tagType: 'info' as const,
  },
  {
    value: 'wrong_book' as const,
    label: '错题本',
    description: '从做错的题目中随机抽取，查漏补缺',
    icon: 'Memo',
    color: '#E6A23C',
    tag: '查漏补缺',
    tagType: 'warning' as const,
  },
  {
    value: 'voice' as const,
    label: '语音背诵',
    description: '语音输入背诵，AI评分，适合完整背诵',
    icon: 'Microphone',
    color: '#F56C6C',
    tag: '高级模式',
    tagType: 'danger' as const,
  },
]

const selectMode = (mode: 'fill_blank' | 'choice' | 'wrong_book' | 'voice') => {
  selectedMode.value = mode
}

const openContentDialog = () => {
  if (selectedMode.value === 'voice') {
    voiceDialogVisible.value = true
  } else {
    contentDialogVisible.value = true
  }
}

const handleContentSelection = (ids: string[]) => {
  selectedContentIds.value = ids
}

const handleVoiceSelection = (items: any[]) => {
  selectedVoiceItems.value = items
}

const startTraining = async () => {
  try {
    if (selectedMode.value === 'voice') {
      if (selectedVoiceItems.value.length === 0) {
        ElMessage.warning('请先选择要背诵的内容')
        return
      }

      const voiceSelections = selectedVoiceItems.value.map(item => ({
        type: item.type,
        content_id: item.contentId,
        chunk_id: item.chunkId,
        content: item.content,
        title: item.title
      }))

      await trainingStore.startTraining({
        mode: selectedMode.value,
        questionCount: voiceSelections.length,
        voiceSelections
      })
    } else if (selectedMode.value === 'wrong_book') {
      await trainingStore.startTraining({
        mode: selectedMode.value,
        questionCount: trainingOptions.value.questionCount,
      })
    } else {
      if (trainingOptions.value.source === 'selected' && selectedContentIds.value.length === 0) {
        ElMessage.warning('请先选择训练内容')
        return
      }

      await trainingStore.startTraining({
        mode: selectedMode.value,
        questionCount: trainingOptions.value.questionCount,
        contentIds: trainingOptions.value.source === 'selected' ? selectedContentIds.value : undefined,
      })
    }
  } catch (error) {
    ElMessage.error('开始训练失败')
  }
}

const submitAnswer = async (answer: string) => {
  await trainingStore.submitAnswer(answer)
}

const submitVoiceAnswer = async (audioBlob: Blob) => {
  try {
    await trainingStore.submitVoiceAnswer(audioBlob)
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '语音提交失败')
  }
}

const nextQuestion = async () => {
  const isLast = trainingStore.currentIndex >= trainingStore.totalQuestions - 1
  if (isLast) {
    await trainingStore.endSession()
    ElMessage.success('训练完成！')
    router.push('/')
  } else {
    trainingStore.nextQuestion()
  }
}

const goBack = () => {
  trainingStore.endSession()
}
</script>

<style scoped>
.training-view {
  padding: 20px;
}

.card-header {
  font-weight: 500;
}

.start-action {
  text-align: center;
  margin-top: 30px;
}

.wrong-book-options {
  margin-top: 30px;
  padding: 20px;
  background-color: #f5f7fa;
  border-radius: 8px;
}

.wrong-book-options h4 {
  margin-bottom: 20px;
  font-size: 16px;
}
</style>
