<template>
  <div class="history-view">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>题目历史</span>
          <el-tag type="info">共 {{ totalRecords }} 条记录，{{ dayGroups.length }} 天</el-tag>
        </div>
      </template>

      <el-empty v-if="!dayGroups.length" description="暂无训练记录" />

      <div v-else class="history-list">
        <el-collapse v-model="activeDays">
          <el-collapse-item
            v-for="group in dayGroups"
            :key="group.dateKey"
            :name="group.dateKey"
          >
            <template #title>
              <div class="day-title">
                <span class="day-label">{{ group.dateLabel }}</span>
                <el-tag type="info" size="small">{{ group.records.length }} 道题</el-tag>
                <el-tag size="small">{{ group.sessionCount }} 次训练</el-tag>
                <el-tag
                  :type="group.correctRate >= 80 ? 'success' : group.correctRate >= 60 ? 'warning' : 'danger'"
                  size="small"
                >
                  正确率 {{ group.correctRate }}%
                </el-tag>
              </div>
            </template>

            <div class="day-content">
              <el-timeline>
                <el-timeline-item
                  v-for="record in group.records"
                  :key="record.id"
                  :type="record.correct ? 'success' : 'warning'"
                >
                  <el-card class="history-item" shadow="hover">
                    <div class="record-header">
                      <div class="record-info">
                        <el-tag
                          :type="record.correct ? 'success' : 'danger'"
                          size="small"
                        >
                          {{ record.correct ? '正确' : '错误' }}
                        </el-tag>
                        <el-tag :type="getModeColor(record.mode)" size="small">
                          {{ modeText(record.mode) }}
                        </el-tag>
                        <span class="score">{{ record.score }}分</span>
                        <span class="record-time">{{ formatTime(record.date) }}</span>
                      </div>
                      <el-button
                        type="primary"
                        size="small"
                        text
                        @click="openRetakeOptions(record)"
                      >
                        <el-icon><RefreshRight /></el-icon>
                        重新作答
                      </el-button>
                    </div>

                    <div class="question-content">
                      <p class="question-text">{{ record.question_text || '题目内容' }}</p>
                    </div>

                    <div class="answer-section">
                      <div class="answer-row">
                        <span class="label">你的答案:</span>
                        <span class="value user-answer">{{ record.user_answer || '未记录' }}</span>
                      </div>
                      <div class="answer-row">
                        <span class="label">正确答案:</span>
                        <span class="value correct-answer">{{ record.correct_answer || '未记录' }}</span>
                      </div>
                    </div>

                    <div v-if="record.explanation" class="feedback-section">
                      <el-divider content-position="left">批改意见</el-divider>
                      <p class="explanation">{{ record.explanation }}</p>
                      <div v-if="record.suggestions && record.suggestions.length" class="suggestions">
                        <p class="suggestion-title">建议:</p>
                        <ul>
                          <li v-for="(suggestion, index) in record.suggestions" :key="index">
                            {{ suggestion }}
                          </li>
                        </ul>
                      </div>
                    </div>
                  </el-card>
                </el-timeline-item>
              </el-timeline>
            </div>
          </el-collapse-item>
        </el-collapse>
      </div>
    </el-card>

    <!-- 重新作答选项对话框 - 使用 TrainingOptions 组件 -->
    <el-dialog
      v-model="retakeOptionsVisible"
      title="重新作答设置"
      width="600px"
      destroy-on-close
    >
      <div v-if="selectedRetakeRecord" class="retake-info">
        <el-alert
          :title="`重新训练: ${modeText(selectedRetakeRecord.mode)} - ${selectedRetakeRecord.question_text || '题目'}`"
          type="info"
          :closable="false"
          style="margin-bottom: 20px;"
        />
        <TrainingOptions
          :options="retakeOptions"
          :selected-content-count="1"
          @open-content-dialog="contentDialogVisible = true"
        />
      </div>

      <template #footer>
        <el-button @click="closeRetakeOptions">取消</el-button>
        <el-button type="primary" @click="startRetakeTraining" :loading="startingRetake">
          开始重新作答
        </el-button>
      </template>
    </el-dialog>

    <!-- 内容选择对话框 -->
    <ContentSelectorDialog
      v-model="contentDialogVisible"
      :contents="contentStore.contents"
      :loading="contentStore.loading"
      @confirm="handleContentSelection"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { trainingApi } from '@/api/training'
import { useTrainingStore } from '@/stores/training'
import { useContentStore } from '@/stores/content'
import { ElMessage } from 'element-plus'
import { RefreshRight } from '@element-plus/icons-vue'
import TrainingOptions from '@/components/training/TrainingOptions.vue'
import ContentSelectorDialog from '@/components/training/ContentSelectorDialog.vue'

interface HistoryRecord {
  id: number
  session_id: string
  question_id: string
  content_id: string
  chunk_id: string
  mode: string
  correct: boolean
  score: number
  user_answer: string
  correct_answer: string
  explanation: string
  suggestions: string[]
  date: string
  question_text?: string
}

interface DayGroup {
  dateKey: string
  dateLabel: string
  records: HistoryRecord[]
  correctRate: number
  sessionCount: number
}

const router = useRouter()
const trainingStore = useTrainingStore()
const contentStore = useContentStore()

const historyRecords = ref<HistoryRecord[]>([])
const loading = ref(false)
const activeDays = ref<string[]>([])

const retakeOptionsVisible = ref(false)
const selectedRetakeRecord = ref<HistoryRecord | null>(null)
const startingRetake = ref(false)
const contentDialogVisible = ref(false)

const retakeOptions = ref({
  source: 'selected',
  questionCount: 10,
})

const totalRecords = computed(() => historyRecords.value.length)

const dayGroups = computed(() => {
  const groups: Map<string, DayGroup> = new Map()

  historyRecords.value.forEach(record => {
    const d = new Date(record.date)
    const dateKey = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`

    if (!groups.has(dateKey)) {
      const today = new Date()
      const todayKey = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}-${String(today.getDate()).padStart(2, '0')}`
      const yesterday = new Date(today)
      yesterday.setDate(yesterday.getDate() - 1)
      const yesterdayKey = `${yesterday.getFullYear()}-${String(yesterday.getMonth() + 1).padStart(2, '0')}-${String(yesterday.getDate()).padStart(2, '0')}`

      let dateLabel: string
      if (dateKey === todayKey) {
        dateLabel = '今天'
      } else if (dateKey === yesterdayKey) {
        dateLabel = '昨天'
      } else {
        dateLabel = new Date(dateKey).toLocaleDateString('zh-CN', {
          year: 'numeric',
          month: 'long',
          day: 'numeric',
          weekday: 'short',
        })
      }

      groups.set(dateKey, {
        dateKey,
        dateLabel,
        records: [],
        correctRate: 0,
        sessionCount: 0,
      })
    }
    groups.get(dateKey)!.records.push(record)
  })

  groups.forEach(group => {
    const correctCount = group.records.filter(r => r.correct).length
    group.correctRate = Math.round((correctCount / group.records.length) * 100)
    group.sessionCount = new Set(group.records.map(r => r.session_id)).size
  })

  return Array.from(groups.values()).sort((a, b) => b.dateKey.localeCompare(a.dateKey))
})

const modeText = (mode: string) => {
  const map: Record<string, string> = {
    fill_blank: '填空题',
    choice: '选择题',
    wrong_book: '错题本',
    voice: '语音题',
  }
  return map[mode] || mode
}

const getModeColor = (mode: string) => {
  const map: Record<string, string> = {
    fill_blank: 'primary',
    choice: 'success',
    wrong_book: 'warning',
    voice: 'danger',
  }
  return map[mode] || 'info'
}

const formatTime = (dateStr: string) => {
  return new Date(dateStr).toLocaleTimeString('zh-CN', {
    hour: '2-digit',
    minute: '2-digit',
  })
}

const fetchHistory = async () => {
  loading.value = true
  try {
    const records = await trainingApi.getTrainingHistory()
    historyRecords.value = records.map((record: any) => ({
      ...record,
      question_text: record.question_text || record.question || `题目 (${record.question_id})`,
    }))

    if (dayGroups.value.length > 0) {
      activeDays.value = [dayGroups.value[0].dateKey]
    }
  } catch (error) {
    ElMessage.error('获取历史记录失败')
  } finally {
    loading.value = false
  }
}

const openRetakeOptions = (record: HistoryRecord) => {
  selectedRetakeRecord.value = record
  retakeOptions.value.questionCount = 1
  retakeOptionsVisible.value = true
}

const closeRetakeOptions = () => {
  retakeOptionsVisible.value = false
  selectedRetakeRecord.value = null
}

const handleContentSelection = (_ids: string[]) => {
  ElMessage.info('重新作答将使用原会话的题目内容')
}

const startRetakeTraining = async () => {
  if (!selectedRetakeRecord.value) return

  startingRetake.value = true
  try {
    const record = selectedRetakeRecord.value

    const contentIds = record.content_id ? [record.content_id] : undefined

    await trainingStore.startTraining({
      mode: record.mode as 'fill_blank' | 'choice' | 'wrong_book' | 'voice',
      questionCount: retakeOptions.value.questionCount,
      contentIds: record.mode === 'wrong_book' ? undefined : contentIds,
    })

    ElMessage.success('开始重新作答！')
    closeRetakeOptions()
    router.push('/training')
  } catch (error) {
    ElMessage.error('开始重新作答失败')
  } finally {
    startingRetake.value = false
  }
}

onMounted(() => {
  fetchHistory()
  contentStore.fetchContents()
})
</script>

<style scoped>
.history-view {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.history-list {
  max-height: calc(100vh - 200px);
  overflow-y: auto;
}

.day-title {
  display: flex;
  align-items: center;
  gap: 15px;
  width: 100%;
}

.day-label {
  font-weight: 600;
  font-size: 15px;
  color: #303133;
}

.day-content {
  padding: 10px 0;
}

.history-item {
  margin-bottom: 10px;
}

.record-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
}

.record-info {
  display: flex;
  align-items: center;
  gap: 10px;
}

.record-time {
  font-size: 12px;
  color: #909399;
}

.score {
  font-weight: bold;
  color: #409EFF;
}

.question-content {
  margin-bottom: 15px;
  padding: 10px;
  background-color: #f5f7fa;
  border-radius: 4px;
}

.question-text {
  margin: 0;
  font-size: 14px;
  color: #303133;
}

.answer-section {
  margin-bottom: 15px;
}

.answer-row {
  display: flex;
  margin-bottom: 8px;
}

.label {
  width: 80px;
  color: #909399;
  font-size: 13px;
}

.value {
  flex: 1;
  font-size: 13px;
}

.user-answer {
  color: #E6A23C;
}

.correct-answer {
  color: #67C23A;
}

.feedback-section {
  margin-top: 15px;
}

.explanation {
  color: #606266;
  font-size: 13px;
  line-height: 1.6;
}

.suggestions {
  margin-top: 10px;
}

.suggestion-title {
  color: #409EFF;
  font-size: 13px;
  font-weight: bold;
  margin-bottom: 5px;
}

.suggestions ul {
  margin: 0;
  padding-left: 20px;
}

.suggestions li {
  color: #606266;
  font-size: 13px;
  margin-bottom: 3px;
}

.retake-info {
  padding: 10px;
}
</style>
