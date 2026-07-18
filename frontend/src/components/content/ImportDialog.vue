<template>
  <el-dialog
    v-model="visible"
    :title="dialogTitle"
    width="640px"
    :close-on-click-modal="!processing"
  >
    <div v-if="processing" class="import-progress">
      <div class="loading-spinner">
        <el-icon class="is-loading" :size="48"><Loading /></el-icon>
      </div>
      <p class="progress-text">AI 正在处理内容，请稍候...</p>
    </div>

    <div v-else-if="pdfConverting" class="import-progress">
      <el-progress :percentage="pdfConvertProgress" />
      <p class="progress-text">正在将 PDF 转换为图片... ({{ pdfConvertedCount }}/{{ pdfTotalPages }})</p>
      <p class="progress-hint">此过程在本地完成，不会上传至服务器</p>
    </div>

    <el-form v-else :model="form" label-width="80px">
      <el-form-item label="标题">
        <el-input v-model="form.title" placeholder="请输入内容标题" />
      </el-form-item>

      <el-tabs v-model="activeTab" class="import-tabs">
        <!-- 文本导入 -->
        <el-tab-pane label="文本导入" name="text">
          <el-form-item :label="editMode ? '新内容（可选）' : '内容'" label-width="80px">
            <el-input
              v-model="form.text"
              type="textarea"
              :rows="8"
              :placeholder="editMode ? '留空则只更新标题和标签，不重新分块' : '请输入要学习的文本内容'"
            />
          </el-form-item>
        </el-tab-pane>

        <!-- PDF 导入 -->
        <el-tab-pane label="PDF 导入" name="pdf" :disabled="editMode">
          <div class="pdf-upload-area">
            <input
              ref="pdfInputRef"
              type="file"
              accept=".pdf"
              style="display: none"
              @change="handlePdfSelect"
            />
            <div
              v-if="!pdfFileName"
              class="pdf-drop-zone"
              @click="pdfInputRef?.click()"
            >
              <el-icon size="48" color="#909399"><Document /></el-icon>
              <p class="drop-text">点击上传 PDF 文件</p>
              <p class="drop-hint">支持 .pdf 格式，文件将先在本地转为图片</p>
            </div>
            <div v-else class="pdf-file-info">
              <div class="file-header">
                <el-icon size="20" color="#E6A23C"><DocumentChecked /></el-icon>
                <span class="file-name">{{ pdfFileName }}</span>
                <el-button link type="danger" size="small" @click="clearPdf">
                  <el-icon><Close /></el-icon>
                </el-button>
              </div>
              <p class="file-meta">共 {{ pdfTotalPages }} 页</p>
              <div class="pdf-preview-list">
                <div
                  v-for="(img, idx) in pdfPreviewImages"
                  :key="idx"
                  class="pdf-preview-thumb"
                >
                  <img :src="img" :alt="`第 ${idx + 1} 页`" />
                  <span class="page-num">{{ idx + 1 }}</span>
                </div>
              </div>
            </div>
          </div>
        </el-tab-pane>
      </el-tabs>

      <el-form-item label="标签">
        <el-select
          v-model="form.tags"
          multiple
          filterable
          allow-create
          placeholder="添加标签"
          style="width: 100%"
        >
          <el-option label="语文" value="语文" />
          <el-option label="数学" value="数学" />
          <el-option label="英语" value="英语" />
          <el-option label="历史" value="历史" />
          <el-option label="地理" value="地理" />
          <el-option label="政治" value="政治" />
          <el-option label="物理" value="物理" />
          <el-option label="化学" value="化学" />
          <el-option label="生物" value="生物" />
          <el-option label="其他" value="其他" />
        </el-select>
      </el-form-item>
    </el-form>

    <template #footer>
      <el-button @click="close" :disabled="processing || pdfConverting">取消</el-button>
      <el-button type="primary" @click="submit" :loading="processing || pdfConverting" :disabled="processing || pdfConverting">
        {{ confirmButtonText }}
      </el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, watch, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { Document, DocumentChecked, Close, Loading } from '@element-plus/icons-vue'
import type { ContentItem } from '@/types'

const props = defineProps<{
  modelValue: boolean
  editMode?: boolean
  editData?: ContentItem | null
}>()

const emit = defineEmits<{
  'update:modelValue': [value: boolean]
  submit: [data: { title: string; text: string; tags: string[]; file_type: string; pages: string[] }]
}>()

const visible = ref(props.modelValue)
const processing = ref(false)
const pdfConverting = ref(false)

const activeTab = ref('text')
const pdfInputRef = ref<HTMLInputElement | null>(null)
const pdfFileName = ref('')
const pdfTotalPages = ref(0)
const pdfConvertedCount = ref(0)
const pdfConvertProgress = ref(0)
const pdfPagesBase64 = ref<string[]>([])
const pdfPreviewImages = ref<string[]>([])

const dialogTitle = computed(() => props.editMode ? '编辑内容' : '导入学习内容')
const confirmButtonText = computed(() => {
  if (processing.value) return '处理中...'
  if (pdfConverting.value) return '转换中...'
  return props.editMode ? '保存' : '导入'
})

const form = ref({
  title: '',
  text: '',
  tags: [] as string[],
})

// 监听 editData 变化，填充表单
watch(() => props.editData, (data) => {
  if (data && props.editMode) {
    form.value.title = data.title || ''
    form.value.tags = data.tags || []
    form.value.text = ''
    activeTab.value = 'text'
    clearPdf()
  }
}, { immediate: true })

watch(() => props.modelValue, (val) => {
  visible.value = val
  if (val && props.editMode && props.editData) {
    form.value.title = props.editData.title || ''
    form.value.tags = props.editData.tags || []
    form.value.text = ''
    activeTab.value = 'text'
    clearPdf()
  }
})

watch(visible, (val) => {
  emit('update:modelValue', val)
})

const close = () => {
  if (!processing.value && !pdfConverting.value) {
    visible.value = false
  }
}

const clearPdf = () => {
  pdfFileName.value = ''
  pdfTotalPages.value = 0
  pdfConvertedCount.value = 0
  pdfConvertProgress.value = 0
  pdfPagesBase64.value = []
  pdfPreviewImages.value = []
  if (pdfInputRef.value) {
    pdfInputRef.value.value = ''
  }
}

const handlePdfSelect = async (event: Event) => {
  const target = event.target as HTMLInputElement
  const file = target.files?.[0]
  if (!file) return

  if (file.type !== 'application/pdf' && !file.name.endsWith('.pdf')) {
    ElMessage?.error?.('请选择 PDF 文件')
    return
  }

  pdfFileName.value = file.name
  await convertPdfToImages(file)
}

const convertPdfToImages = async (file: File) => {
  pdfConverting.value = true
  pdfConvertProgress.value = 0
  pdfConvertedCount.value = 0
  pdfPagesBase64.value = []
  pdfPreviewImages.value = []

  try {
    // 动态导入 pdfjs-dist
    const pdfjsLib = await import('pdfjs-dist')
    // 配置 worker（使用 CDN 作为可靠 fallback）
    const version = (pdfjsLib as any).version || '4.0.0'
    pdfjsLib.GlobalWorkerOptions.workerSrc = `https://cdnjs.cloudflare.com/ajax/libs/pdf.js/${version}/pdf.worker.min.mjs`

    const arrayBuffer = await file.arrayBuffer()
    const pdfDoc = await pdfjsLib.getDocument({ data: arrayBuffer }).promise

    pdfTotalPages.value = pdfDoc.numPages

    for (let i = 1; i <= pdfDoc.numPages; i++) {
      const page = await pdfDoc.getPage(i)
      // 使用 2x 缩放以获得更好的 OCR 质量
      const viewport = page.getViewport({ scale: 2 })
      const canvas = document.createElement('canvas')
      const context = canvas.getContext('2d')!
      canvas.width = viewport.width
      canvas.height = viewport.height

      await page.render({ canvasContext: context, viewport }).promise

      // 获取 base64（不含 data:image/png;base64, 前缀）
      const dataUrl = canvas.toDataURL('image/png')
      const base64 = dataUrl.split(',')[1]
      pdfPagesBase64.value.push(base64)
      pdfPreviewImages.value.push(dataUrl)

      pdfConvertedCount.value = i
      pdfConvertProgress.value = Math.round((i / pdfDoc.numPages) * 100)
    }

    pdfDoc.destroy()
  } catch (error) {
    console.error('PDF 转换失败:', error)
    ElMessage?.error?.('PDF 转换失败，请检查文件是否有效')
    clearPdf()
  } finally {
    pdfConverting.value = false
  }
}

const submit = async () => {
  if (!form.value.title) {
    return
  }

  const isPdfMode = activeTab.value === 'pdf' && !props.editMode

  if (!props.editMode && !isPdfMode && !form.value.text) {
    return
  }

  if (isPdfMode && pdfPagesBase64.value.length === 0) {
    ElMessage?.warning?.('请先选择 PDF 文件')
    return
  }

  processing.value = true

  emit('submit', {
    title: form.value.title,
    text: form.value.text || '',
    tags: form.value.tags,
    file_type: isPdfMode ? 'pdf' : 'text',
    pages: isPdfMode ? pdfPagesBase64.value : [],
  })
}

const finish = (success: boolean) => {
  processing.value = false
  if (success) {
    visible.value = false
    form.value = { title: '', text: '', tags: [] }
    clearPdf()
    activeTab.value = 'text'
  }
}

defineExpose({ finish })
</script>


<style scoped>
.import-progress {
  padding: 40px 20px;
  text-align: center;
}

.loading-spinner {
  margin-bottom: 20px;
}

.progress-text {
  margin: 0;
  font-size: 14px;
  color: #606266;
}

.import-tabs :deep(.el-tabs__content) {
  padding: 8px 0;
}

.pdf-upload-area {
  min-height: 200px;
}

.pdf-drop-zone {
  border: 2px dashed #dcdfe6;
  border-radius: 8px;
  padding: 40px 20px;
  text-align: center;
  cursor: pointer;
  transition: all 0.3s;
}

.pdf-drop-zone:hover {
  border-color: #409eff;
  background-color: #f5f7fa;
}

.drop-text {
  margin: 12px 0 4px;
  font-size: 14px;
  color: #606266;
}

.drop-hint {
  margin: 0;
  font-size: 12px;
  color: #909399;
}

.pdf-file-info {
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  padding: 12px 16px;
  background: #fafafa;
}

.file-header {
  display: flex;
  align-items: center;
  gap: 8px;
}

.file-name {
  flex: 1;
  font-size: 14px;
  color: #303133;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.file-meta {
  margin: 6px 0 10px;
  font-size: 12px;
  color: #909399;
}

.pdf-preview-list {
  display: flex;
  gap: 8px;
  overflow-x: auto;
  padding-bottom: 4px;
}

.pdf-preview-thumb {
  position: relative;
  flex-shrink: 0;
  width: 80px;
  height: 110px;
  border: 1px solid #dcdfe6;
  border-radius: 4px;
  overflow: hidden;
  background: #fff;
}

.pdf-preview-thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.pdf-preview-thumb .page-num {
  position: absolute;
  bottom: 2px;
  right: 4px;
  font-size: 10px;
  color: #fff;
  background: rgba(0, 0, 0, 0.5);
  padding: 0 4px;
  border-radius: 2px;
}
</style>
