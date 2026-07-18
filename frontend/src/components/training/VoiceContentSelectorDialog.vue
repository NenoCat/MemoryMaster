<template>
  <el-dialog
    v-model="visible"
    title="选择背诵内容"
    width="800px"
    :close-on-click-modal="false"
  >
    <el-alert
      title="语音背诵说明"
      type="info"
      :closable="false"
      style="margin-bottom: 20px;"
    >
      <template #default>
        <p>请选择要背诵的内容：</p>
        <ul style="margin: 8px 0; padding-left: 20px;">
          <li>选择<strong>全文背诵</strong>：背诵整篇文章的完整内容</li>
          <li>选择<strong>片段背诵</strong>：选择特定的片段进行背诵</li>
        </ul>
      </template>
    </el-alert>

    <el-collapse v-model="activeCollapse" v-loading="loading">
      <el-collapse-item
        v-for="content in contents"
        :key="content.id"
        :name="content.id"
      >
        <template #title>
          <div class="content-header">
            <el-checkbox
              v-model="contentSelections[content.id]"
              :indeterminate="isContentIndeterminate(content.id)"
              @change="(val: boolean) => handleContentCheck(content.id, val)"
              @click.stop
            >
              {{ content.title }}
            </el-checkbox>
            <el-tag size="small" type="info">{{ content.chunks?.length || 0 }} 个片段</el-tag>
          </div>
        </template>

        <div class="chunks-container">
          <div class="chunk-actions">
            <el-button
              size="small"
              type="primary"
              link
              @click="selectAllChunks(content.id)"
            >
              全选片段
            </el-button>
            <el-button
              size="small"
              link
              @click="clearChunkSelection(content.id)"
            >
              清除选择
            </el-button>
            <el-button
              size="small"
              type="success"
              link
              @click="selectFullText(content.id)"
            >
              选择全文背诵
            </el-button>
          </div>

          <div
            v-for="(chunk, index) in content.chunks"
            :key="chunk.id"
            class="chunk-item"
          >
            <el-checkbox
              v-model="chunkSelections[chunk.id]"
              @change="handleChunkCheck(content.id)"
            >
              <div class="chunk-content">
                <el-tag size="small" type="warning" style="margin-right: 8px;">
                  片段 {{ index + 1 }}
                </el-tag>
                <span class="chunk-text">{{ truncateText(chunk.content, 100) }}</span>
              </div>
            </el-checkbox>
          </div>
        </div>
      </el-collapse-item>
    </el-collapse>

    <template #footer>
      <div class="dialog-footer">
        <span class="selected-count">
          已选择 {{ selectedItems.length }} 项背诵内容
        </span>
        <div>
          <el-button @click="close">取消</el-button>
          <el-button type="primary" @click="confirm" :disabled="selectedItems.length === 0">
            确定
          </el-button>
        </div>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, watch, computed } from 'vue'
import type { ContentItem } from '@/types'

interface SelectedItem {
  type: 'full' | 'chunk'
  contentId: string
  chunkId?: string
  content: string
  title: string
}

const props = defineProps<{
  modelValue: boolean
  contents: ContentItem[]
  loading: boolean
}>()

const emit = defineEmits<{
  'update:modelValue': [value: boolean]
  confirm: [items: SelectedItem[]]
}>()

const visible = ref(props.modelValue)
const activeCollapse = ref<string[]>([])
const contentSelections = ref<Record<string, boolean>>({})
const chunkSelections = ref<Record<string, boolean>>({})
const fullTextSelections = ref<Record<string, boolean>>({})

watch(() => props.modelValue, (val) => {
  visible.value = val
  if (val) {
    initSelections()
  }
})

watch(visible, (val) => {
  emit('update:modelValue', val)
})

const initSelections = () => {
  contentSelections.value = {}
  chunkSelections.value = {}
  fullTextSelections.value = {}
  
  props.contents.forEach(content => {
    contentSelections.value[content.id] = false
    fullTextSelections.value[content.id] = false
    content.chunks?.forEach(chunk => {
      chunkSelections.value[chunk.id] = false
    })
  })
}

const selectedItems = computed<SelectedItem[]>(() => {
  const items: SelectedItem[] = []
  
  props.contents.forEach(content => {
    if (fullTextSelections.value[content.id]) {
      const fullText = content.chunks?.map(c => c.content).join('\n\n') || ''
      items.push({
        type: 'full',
        contentId: content.id,
        content: fullText,
        title: `${content.title}（全文）`
      })
    } else {
      content.chunks?.forEach(chunk => {
        if (chunkSelections.value[chunk.id]) {
          items.push({
            type: 'chunk',
            contentId: content.id,
            chunkId: chunk.id,
            content: chunk.content,
            title: `${content.title} - 片段`
          })
        }
      })
    }
  })
  
  return items
})

const isContentIndeterminate = (contentId: string) => {
  if (fullTextSelections.value[contentId]) return false
  
  const content = props.contents.find(c => c.id === contentId)
  if (!content || !content.chunks) return false
  
  const selectedCount = content.chunks.filter(c => chunkSelections.value[c.id]).length
  return selectedCount > 0 && selectedCount < content.chunks.length
}

const handleContentCheck = (contentId: string, checked: boolean) => {
  const content = props.contents.find(c => c.id === contentId)
  if (!content || !content.chunks) return
  
  if (checked) {
    fullTextSelections.value[contentId] = true
    content.chunks.forEach(chunk => {
      chunkSelections.value[chunk.id] = false
    })
  } else {
    fullTextSelections.value[contentId] = false
  }
}

const handleChunkCheck = (contentId: string) => {
  fullTextSelections.value[contentId] = false
  
  const content = props.contents.find(c => c.id === contentId)
  if (!content || !content.chunks) return
  
  const allSelected = content.chunks.every(c => chunkSelections.value[c.id])
  contentSelections.value[contentId] = allSelected
}

const selectAllChunks = (contentId: string) => {
  const content = props.contents.find(c => c.id === contentId)
  if (!content || !content.chunks) return
  
  fullTextSelections.value[contentId] = false
  content.chunks.forEach(chunk => {
    chunkSelections.value[chunk.id] = true
  })
  contentSelections.value[contentId] = true
}

const clearChunkSelection = (contentId: string) => {
  const content = props.contents.find(c => c.id === contentId)
  if (!content || !content.chunks) return
  
  fullTextSelections.value[contentId] = false
  content.chunks.forEach(chunk => {
    chunkSelections.value[chunk.id] = false
  })
  contentSelections.value[contentId] = false
}

const selectFullText = (contentId: string) => {
  const content = props.contents.find(c => c.id === contentId)
  if (!content || !content.chunks) return
  
  fullTextSelections.value[contentId] = true
  content.chunks.forEach(chunk => {
    chunkSelections.value[chunk.id] = false
  })
  contentSelections.value[contentId] = true
}

const truncateText = (text: string, maxLength: number) => {
  if (text.length <= maxLength) return text
  return text.substring(0, maxLength) + '...'
}

const close = () => {
  visible.value = false
}

const confirm = () => {
  if (selectedItems.value.length === 0) return
  emit('confirm', selectedItems.value)
  visible.value = false
}
</script>

<style scoped>
.content-header {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
}

.chunks-container {
  padding: 10px 20px;
}

.chunk-actions {
  margin-bottom: 12px;
  display: flex;
  gap: 8px;
}

.chunk-item {
  padding: 8px 0;
  border-bottom: 1px solid #f0f0f0;
}

.chunk-item:last-child {
  border-bottom: none;
}

.chunk-content {
  display: flex;
  align-items: flex-start;
}

.chunk-text {
  color: #606266;
  font-size: 14px;
  line-height: 1.5;
}

.dialog-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.selected-count {
  color: #606266;
  font-size: 14px;
}
</style>
