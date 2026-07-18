<template>
  <div v-if="!loading && contents.length === 0" class="empty-state">
    <el-empty description="暂无内容，点击上方按钮导入">
      <el-button type="primary" @click="$emit('import')">
        <el-icon><Plus /></el-icon>
        导入内容
      </el-button>
    </el-empty>
  </div>
  <el-table v-else :data="contents" v-loading="loading" stripe>
    <el-table-column prop="title" label="标题" min-width="200" />
    <el-table-column prop="tags" label="标签" min-width="150">
      <template #default="{ row }">
        <el-tag v-for="tag in row.tags" :key="tag" size="small" class="mr-5">
          {{ tag }}
        </el-tag>
      </template>
    </el-table-column>
    <el-table-column prop="chunks.length" label="分块数" width="100" />
    <el-table-column prop="createdAt" label="创建时间" width="180">
      <template #default="{ row }">
        {{ formatDate(row.createdAt) }}
      </template>
    </el-table-column>
    <el-table-column label="操作" width="250" fixed="right">
      <template #default="{ row }">
        <el-button type="primary" size="small" @click="$emit('view', row)">
          查看
        </el-button>
        <el-button type="warning" size="small" @click="$emit('edit', row)">
          编辑
        </el-button>
        <el-button type="danger" size="small" @click="$emit('delete', row.id)">
          删除
        </el-button>
      </template>
    </el-table-column>
  </el-table>
</template>

<script setup lang="ts">
import type { ContentItem } from '@/types'

defineProps<{
  contents: ContentItem[]
  loading: boolean
}>()

defineEmits<{
  import: []
  view: [item: ContentItem]
  edit: [item: ContentItem]
  delete: [id: string]
}>()

const formatDate = (dateStr: string) => {
  if (!dateStr) return '未知时间'
  const date = new Date(dateStr)
  if (isNaN(date.getTime())) return '未知时间'
  return date.toLocaleString('zh-CN')
}
</script>

<style scoped>
.empty-state {
  padding: 40px;
}

.mr-5 {
  margin-right: 5px;
}
</style>
