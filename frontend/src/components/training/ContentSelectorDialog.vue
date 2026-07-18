<template>
  <el-dialog
    v-model="visible"
    title="选择训练内容"
    width="700px"
    :close-on-click-modal="false"
  >
    <el-table
      :data="contents"
      style="width: 100%"
      @selection-change="handleSelectionChange"
      v-loading="loading"
      height="400"
    >
      <el-table-column type="selection" width="55" />
      <el-table-column prop="title" label="标题" min-width="200" />
      <el-table-column prop="tags" label="标签" min-width="150">
        <template #default="{ row }">
          <el-tag v-for="tag in row.tags" :key="tag" size="small" class="tag-item">
            {{ tag }}
          </el-tag>
          <span v-if="!row.tags || row.tags.length === 0" class="no-tags">无标签</span>
        </template>
      </el-table-column>
      <el-table-column prop="chunks" label="分块数" width="100">
        <template #default="{ row }">
          {{ row.chunks?.length || 0 }}
        </template>
      </el-table-column>
      <el-table-column prop="createdAt" label="创建时间" width="150">
        <template #default="{ row }">
          {{ formatDate(row.createdAt) }}
        </template>
      </el-table-column>
    </el-table>
    <template #footer>
      <div class="dialog-footer">
        <span class="selected-count">已选择 {{ selectedIds.length }} 项</span>
        <div>
          <el-button @click="close">取消</el-button>
          <el-button type="primary" @click="confirm">确定</el-button>
        </div>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import type { ContentItem } from '@/types'

const props = defineProps<{
  modelValue: boolean
  contents: ContentItem[]
  loading: boolean
}>()

const emit = defineEmits<{
  'update:modelValue': [value: boolean]
  confirm: [ids: string[]]
}>()

const visible = ref(props.modelValue)
const selectedIds = ref<string[]>([])

watch(() => props.modelValue, (val) => {
  visible.value = val
})

watch(visible, (val) => {
  emit('update:modelValue', val)
})

const handleSelectionChange = (selection: ContentItem[]) => {
  selectedIds.value = selection.map(item => item.id)
}

const formatDate = (dateStr: string) => {
  if (!dateStr) return '-'
  const date = new Date(dateStr)
  return date.toLocaleDateString('zh-CN')
}

const close = () => {
  visible.value = false
}

const confirm = () => {
  if (selectedIds.value.length === 0) {
    return
  }
  emit('confirm', selectedIds.value)
  visible.value = false
}
</script>

<style scoped>
.tag-item {
  margin-right: 4px;
  margin-bottom: 4px;
}

.no-tags {
  color: #909399;
  font-size: 12px;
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
