<template>
  <el-card>
    <template #header>
      <div class="card-header">
        <span>最近学习内容</span>
      </div>
    </template>
    <el-table :data="contents" v-loading="loading">
      <el-table-column prop="title" label="标题" />
      <el-table-column prop="tags" label="标签">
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
    </el-table>
  </el-card>
</template>

<script setup lang="ts">
import type { ContentItem } from '@/types'

defineProps<{
  contents: ContentItem[]
  loading: boolean
}>()

const formatDate = (dateStr: string) => {
  if (!dateStr) return '未知时间'
  const date = new Date(dateStr)
  if (isNaN(date.getTime())) return '未知时间'
  return date.toLocaleString('zh-CN')
}
</script>

<style scoped>
.card-header {
  font-weight: 500;
}

.mr-5 {
  margin-right: 5px;
}
</style>
