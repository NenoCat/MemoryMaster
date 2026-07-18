<template>
  <el-dialog v-model="visible" title="内容详情" width="700px">
    <div v-if="content">
      <h3>{{ content.title }}</h3>
      <div class="content-tags">
        <el-tag v-for="tag in content.tags" :key="tag" class="mr-5">
          {{ tag }}
        </el-tag>
      </div>
      <el-divider />
      <div class="chunks-list">
        <el-card v-for="(chunk, index) in content.chunks" :key="chunk.id" class="chunk-card">
          <template #header>
            <div class="chunk-header">
              <span>分块 {{ index + 1 }}</span>
              <div class="chunk-actions">
                <el-tag size="small" :type="difficultyType(chunk.difficulty)">
                  {{ difficultyText(chunk.difficulty) }}
                </el-tag>
                <el-button 
                  size="small" 
                  :type="playingChunkId === chunk.id ? 'warning' : 'success'" 
                  plain 
                  @click="playTTS(chunk)"
                  :loading="playingChunkId === chunk.id && !audioElement"
                >
                  <el-icon><VideoPlay /></el-icon>
                  {{ playingChunkId === chunk.id ? '停止' : '播放' }}
                </el-button>
                <el-button size="small" type="primary" plain @click="openAnkiDialog(chunk)">
                  <el-icon><Tickets /></el-icon>
                  制卡
                </el-button>
              </div>
            </div>
          </template>
          <p>{{ chunk.content }}</p>
          <div class="chunk-keywords">
            <el-tag v-for="kw in chunk.keywords" :key="kw" size="small" type="info" class="mr-5">
              {{ kw }}
            </el-tag>
          </div>
        </el-card>
      </div>

      <!-- 相似内容推荐 -->
      <el-divider />
      <div class="similar-section">
        <h4>
          <el-icon><Connection /></el-icon>
          相关内容推荐
        </h4>
        <el-skeleton v-if="loadingSimilar" :rows="2" animated />
        <div v-else-if="similarChunks.length > 0" class="similar-list">
          <el-card
            v-for="item in similarChunks"
            :key="item.chunkId"
            class="similar-card"
            shadow="hover"
            @click="viewSimilarContent(item.contentId)"
          >
            <div class="similar-content">
              <p class="similar-text">{{ item.content }}</p>
              <div class="similar-meta">
                <el-tag size="small" type="info">相似度 {{ item.similarity }}%</el-tag>
                <el-tag size="small" :type="difficultyType(item.difficulty)">
                  {{ difficultyText(item.difficulty) }}
                </el-tag>
              </div>
            </div>
          </el-card>
        </div>
        <el-empty v-else description="暂无相似内容推荐" :image-size="60" />
      </div>
    </div>
  </el-dialog>

  <AnkiCardDialog
    v-model="showAnkiDialog"
    :chunk="selectedChunk"
    :content-id="content?.id || ''"
  />
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { Connection, Tickets, VideoPlay } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import type { ContentItem, ContentChunk } from '@/types'
import { contentApi, type SimilarChunk } from '@/api/content'
import { axiosInstance } from '@/api/client'
import AnkiCardDialog from './AnkiCardDialog.vue'

const props = defineProps<{
  modelValue: boolean
  content: ContentItem | null
}>()

const emit = defineEmits<{
  'update:modelValue': [value: boolean]
  'view-similar': [contentId: string]
}>()

const visible = ref(props.modelValue)
const similarChunks = ref<SimilarChunk[]>([])
const loadingSimilar = ref(false)
const showAnkiDialog = ref(false)
const selectedChunk = ref<ContentChunk | null>(null)
const playingChunkId = ref<string | null>(null)
const audioElement = ref<HTMLAudioElement | null>(null)
let currentBlobUrl: string | null = null

watch(() => props.modelValue, (val) => {
  visible.value = val
  if (val && props.content) {
    loadSimilarContent()
  }
  if (!val) {
    stopAudio()
  }
})

watch(visible, (val) => {
  emit('update:modelValue', val)
})

const loadSimilarContent = async () => {
  if (!props.content) return
  loadingSimilar.value = true
  try {
    const result = await contentApi.getSimilarContent(props.content.id)
    similarChunks.value = result
  } catch (error) {
    console.error('获取相似内容失败:', error)
    similarChunks.value = []
  } finally {
    loadingSimilar.value = false
  }
}

const openAnkiDialog = (chunk: ContentChunk) => {
  selectedChunk.value = chunk
  showAnkiDialog.value = true
}

const viewSimilarContent = (contentId: string) => {
  emit('view-similar', contentId)
}

const playTTS = async (chunk: ContentChunk) => {
  if (!props.content) return

  if (playingChunkId.value === chunk.id) {
    stopAudio()
    return
  }

  stopAudio()

  try {
    playingChunkId.value = chunk.id
    const audioUrl = `/content/${props.content.id}/chunks/${chunk.id}/tts`
    
    const response = await axiosInstance.get(audioUrl, {
      responseType: 'arraybuffer',
      timeout: 60000
    })
    
    const blob = new Blob([response as any], { type: 'audio/wav' })
    currentBlobUrl = URL.createObjectURL(blob)
    
    if (!audioElement.value) {
      audioElement.value = new Audio()
    }
    
    audioElement.value.src = currentBlobUrl
    await audioElement.value.play()
    
    audioElement.value.onended = () => {
      playingChunkId.value = null
      if (currentBlobUrl) {
        URL.revokeObjectURL(currentBlobUrl)
        currentBlobUrl = null
      }
    }
    
    audioElement.value.onerror = () => {
      playingChunkId.value = null
      if (currentBlobUrl) {
        URL.revokeObjectURL(currentBlobUrl)
        currentBlobUrl = null
      }
      ElMessage.error('音频播放失败')
    }
  } catch (error: any) {
    playingChunkId.value = null
    console.error('TTS播放错误:', error)
    if (error.response?.status === 503) {
      ElMessage.error('TTS服务未配置')
    } else if (error.response?.status === 401) {
      ElMessage.error('请先登录')
    } else {
      ElMessage.error('播放失败，请重试')
    }
  }
}

const stopAudio = () => {
  if (audioElement.value) {
    audioElement.value.pause()
    audioElement.value.currentTime = 0
  }
  if (currentBlobUrl) {
    URL.revokeObjectURL(currentBlobUrl)
    currentBlobUrl = null
  }
  playingChunkId.value = null
}

const difficultyType = (difficulty: string) => {
  const typeMap: Record<string, string> = {
    easy: 'success',
    medium: 'warning',
    hard: 'danger',
  }
  return typeMap[difficulty] || 'info'
}

const difficultyText = (difficulty: string) => {
  const textMap: Record<string, string> = {
    easy: '简单',
    medium: '中等',
    hard: '困难',
  }
  return textMap[difficulty] || difficulty
}
</script>

<style scoped>
.mr-5 {
  margin-right: 5px;
}

.content-tags {
  margin-top: 10px;
}

.chunks-list {
  max-height: 400px;
  overflow-y: auto;
}

.chunk-card {
  margin-bottom: 15px;
}

.chunk-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.chunk-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.chunk-keywords {
  margin-top: 10px;
}

.similar-section {
  margin-top: 10px;
}

.similar-section h4 {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 0 0 12px 0;
  font-size: 15px;
  color: #303133;
}

.similar-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.similar-card {
  cursor: pointer;
  transition: all 0.3s;
}

.similar-card:hover {
  transform: translateX(4px);
  border-color: #409eff;
}

.similar-content {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.similar-text {
  margin: 0;
  font-size: 13px;
  color: #606266;
  line-height: 1.6;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.similar-meta {
  display: flex;
  gap: 8px;
  align-items: center;
}
</style>
