<template>
  <el-dialog v-model="visible" title="Anki 闪卡管理" width="650px" @close="handleClose">
    <div v-if="chunk">
      <div class="chunk-preview">
        <p class="chunk-text">{{ chunk.content }}</p>
        <div class="chunk-meta">
          <el-tag v-for="kw in chunk.keywords.slice(0, 5)" :key="kw" size="small" type="info" class="mr-5">
            {{ kw }}
          </el-tag>
        </div>
      </div>

      <el-divider />

      <!-- 已有卡片列表 -->
      <div class="cards-section">
        <div class="section-header">
          <h4>已有卡片 ({{ cards.length }})</h4>
          <el-button type="primary" size="small" :loading="generating" @click="handleGenerate">
            <el-icon><MagicStick /></el-icon>
            AI 自动制卡
          </el-button>
        </div>

        <el-skeleton v-if="loadingCards" :rows="2" animated />
        <div v-else-if="cards.length > 0" class="cards-list">
          <el-card v-for="card in cards" :key="card.id" class="anki-card" shadow="hover">
            <div class="card-content">
              <div class="card-side">
                <span class="side-label">正面</span>
                <p class="side-text">{{ card.front }}</p>
              </div>
              <el-divider direction="vertical" />
              <div class="card-side">
                <span class="side-label">背面</span>
                <p class="side-text">{{ card.back }}</p>
              </div>
              <div class="card-actions">
                <el-tag size="small" :type="card.cardType === 'cloze' ? 'warning' : 'success'">
                  {{ card.cardType === 'cloze' ? '填空' : '问答' }}
                </el-tag>
                <el-button size="small" type="danger" link @click="handleDeleteCard(card.id)">
                  <el-icon><Delete /></el-icon>
                </el-button>
              </div>
            </div>
            <div v-if="card.dueAt" class="card-due">
              <span class="due-label">下次复习:</span>
              <span>{{ formatDate(card.dueAt) }}</span>
              <span class="due-label ml-10">间隔:</span>
              <span>{{ card.interval }}天</span>
            </div>
          </el-card>
        </div>
        <el-empty v-else description="暂无卡片，点击 AI 自动制卡" :image-size="50" />
      </div>

      <el-divider />

      <!-- 手动添加卡片 -->
      <div class="manual-section">
        <h4>手动添加</h4>
        <el-form :model="manualForm" label-width="80px" size="small">
          <el-form-item label="卡片类型">
            <el-radio-group v-model="manualForm.cardType">
              <el-radio value="basic">问答卡</el-radio>
              <el-radio value="cloze">填空卡</el-radio>
            </el-radio-group>
          </el-form-item>
          <el-form-item label="正面">
            <el-input v-model="manualForm.front" type="textarea" :rows="2" placeholder="输入问题或挖空文本" />
          </el-form-item>
          <el-form-item label="背面">
            <el-input v-model="manualForm.back" type="textarea" :rows="2" placeholder="输入答案或完整原文" />
          </el-form-item>
          <el-form-item>
            <el-button type="success" @click="handleManualCreate" :disabled="!manualForm.front || !manualForm.back">
              添加卡片
            </el-button>
          </el-form-item>
        </el-form>
      </div>
    </div>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { MagicStick, Delete } from '@element-plus/icons-vue'
import type { ContentChunk, AnkiCard } from '@/types'
import { ankiApi } from '@/api/anki'

const props = defineProps<{
  modelValue: boolean
  chunk: ContentChunk | null
  contentId: string
}>()

const emit = defineEmits<{
  'update:modelValue': [value: boolean]
}>()

const visible = ref(props.modelValue)
const loadingCards = ref(false)
const generating = ref(false)
const cards = ref<AnkiCard[]>([])

const manualForm = ref({
  front: '',
  back: '',
  cardType: 'basic' as 'basic' | 'cloze',
})

watch(() => props.modelValue, (val) => {
  visible.value = val
  if (val && props.chunk) {
    loadCards()
  }
})

watch(visible, (val) => {
  emit('update:modelValue', val)
})

const loadCards = async () => {
  if (!props.chunk) return
  loadingCards.value = true
  try {
    const result = await ankiApi.getChunkCards(props.chunk.id)
    cards.value = result.cards
  } catch (error) {
    console.error('获取卡片失败:', error)
    cards.value = []
  } finally {
    loadingCards.value = false
  }
}

const handleGenerate = async () => {
  if (!props.chunk) return
  generating.value = true
  try {
    const result = await ankiApi.generateCards(props.chunk.id)
    cards.value = result.cards
    ElMessage.success(`已生成 ${result.totalCount} 张卡片`)
  } catch (error) {
    console.error('生成卡片失败:', error)
    ElMessage.error('生成卡片失败')
  } finally {
    generating.value = false
  }
}

const handleManualCreate = async () => {
  if (!props.chunk || !manualForm.value.front || !manualForm.value.back) return
  try {
    const card = await ankiApi.createCardManual(
      props.chunk.id,
      manualForm.value.front,
      manualForm.value.back,
      manualForm.value.cardType,
    )
    cards.value.push(card)
    manualForm.value = { front: '', back: '', cardType: 'basic' }
    ElMessage.success('卡片添加成功')
  } catch (error) {
    console.error('添加卡片失败:', error)
    ElMessage.error('添加卡片失败')
  }
}

const handleDeleteCard = async (cardId: string) => {
  try {
    await ElMessageBox.confirm('确定删除这张卡片？', '提示', { type: 'warning' })
    await ankiApi.deleteCard(cardId)
    cards.value = cards.value.filter(c => c.id !== cardId)
    ElMessage.success('卡片已删除')
  } catch {
    // 用户取消
  }
}

const formatDate = (dateStr: string) => {
  const date = new Date(dateStr)
  if (isNaN(date.getTime())) return dateStr
  return `${date.getMonth() + 1}月${date.getDate()}日`
}

const handleClose = () => {
  manualForm.value = { front: '', back: '', cardType: 'basic' }
}
</script>

<style scoped>
.mr-5 { margin-right: 5px; }
.ml-10 { margin-left: 10px; }

.chunk-preview {
  background: #f5f7fa;
  border-radius: 8px;
  padding: 12px;
}

.chunk-text {
  margin: 0 0 8px 0;
  font-size: 13px;
  line-height: 1.6;
  color: #303133;
}

.chunk-meta {
  display: flex;
  gap: 5px;
  flex-wrap: wrap;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.section-header h4 {
  margin: 0;
  font-size: 14px;
  color: #303133;
}

.cards-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
  max-height: 260px;
  overflow-y: auto;
}

.anki-card .card-content {
  display: flex;
  align-items: stretch;
  gap: 8px;
}

.anki-card .card-side {
  flex: 1;
  min-width: 0;
}

.side-label {
  font-size: 11px;
  color: #909399;
  display: block;
  margin-bottom: 4px;
}

.side-text {
  margin: 0;
  font-size: 13px;
  line-height: 1.5;
  color: #303133;
  word-break: break-all;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.card-actions {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 4px;
  flex-shrink: 0;
}

.card-due {
  margin-top: 8px;
  font-size: 12px;
  color: #909399;
}

.due-label {
  color: #909399;
}

.manual-section h4 {
  margin: 0 0 12px 0;
  font-size: 14px;
  color: #303133;
}
</style>
