<template>
  <div class="content-view">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>内容库</span>
          <el-button type="primary" @click="openImport">
            <el-icon><Plus /></el-icon>
            导入内容
          </el-button>
        </div>
      </template>

      <!-- 搜索栏 -->
      <div class="search-bar">
        <el-input
          v-model="searchQuery"
          placeholder="搜索内容..."
          clearable
          @keyup.enter="handleSearch"
        >
          <template #append>
            <el-button @click="handleSearch">
              <el-icon><Search /></el-icon>
            </el-button>
          </template>
        </el-input>
      </div>

      <!-- 搜索结果 -->
      <div v-if="showSearchResults" class="search-results">
        <div class="search-header">
          <span>"{{ searchQuery }}" 的搜索结果 ({{ searchResults.length }})</span>
          <el-button link type="primary" @click="clearSearch">清除搜索</el-button>
        </div>
        <el-skeleton v-if="searchLoading" :rows="3" animated />
        <div v-else-if="searchResults.length > 0" class="result-list">
          <el-card
            v-for="item in searchResults"
            :key="item.chunkId"
            class="search-result-card"
            shadow="hover"
            @click="viewSearchResult(item.contentId)"
          >
            <div class="result-content">
              <h4>{{ item.title || '未命名内容' }}</h4>
              <p class="result-text">{{ item.content }}</p>
              <div class="result-meta">
                <el-tag size="small" type="info">{{ item.difficulty === 'easy' ? '简单' : item.difficulty === 'hard' ? '困难' : '中等' }}</el-tag>
                <el-tag
                  v-for="tag in item.tags.slice(0, 3)"
                  :key="tag"
                  size="small"
                  class="ml-5"
                >
                  {{ tag }}
                </el-tag>
              </div>
            </div>
          </el-card>
        </div>
        <el-empty v-else description="未找到相关内容" :image-size="60" />
      </div>

      <!-- 内容列表 -->
      <ContentTable
        v-else
        :contents="contentStore.contents"
        :loading="contentStore.loading"
        @import="openImport"
        @view="viewContent"
        @edit="editContent"
        @delete="deleteContent"
      />
    </el-card>

    <ImportDialog
      v-model="showImportDialog"
      ref="importDialogRef"
      :edit-mode="isEditMode"
      :edit-data="editContentData"
      @submit="handleImportOrUpdate"
    />

    <ContentDetailDialog
      v-model="showDetailDialog"
      :content="selectedContent"
      @view-similar="viewContentById"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Search } from '@element-plus/icons-vue'
import { useContentStore } from '@/stores/content'
import type { ContentItem } from '@/types'
import ContentTable from '@/components/content/ContentTable.vue'
import ImportDialog from '@/components/content/ImportDialog.vue'
import ContentDetailDialog from '@/components/content/ContentDetailDialog.vue'
import { contentApi, type SearchResult } from '@/api/content'

const contentStore = useContentStore()

const showImportDialog = ref(false)
const showDetailDialog = ref(false)
const selectedContent = ref<ContentItem | null>(null)
const isEditMode = ref(false)
const editContentData = ref<ContentItem | null>(null)
const editContentId = ref('')
const importDialogRef = ref<InstanceType<typeof ImportDialog> | null>(null)

// 搜索相关
const searchQuery = ref('')
const showSearchResults = ref(false)
const searchLoading = ref(false)
const searchResults = ref<SearchResult[]>([])

const openImport = () => {
  isEditMode.value = false
  editContentData.value = null
  editContentId.value = ''
  showImportDialog.value = true
}

const handleImportOrUpdate = async (data: { title: string; text: string; tags: string[]; file_type: string; pages: string[] }) => {
  try {
    if (isEditMode.value && editContentId.value) {
      await contentStore.updateContent(editContentId.value, data)
      importDialogRef.value?.finish(true)
      ElMessage.success('更新成功')
    } else {
      await contentStore.importContent(data)
      importDialogRef.value?.finish(true)
      ElMessage.success('导入成功')
    }
  } catch (error) {
    importDialogRef.value?.finish(false)
    ElMessage.error(isEditMode.value ? '更新失败' : '导入失败')
  }
}

const viewContent = (content: ContentItem) => {
  selectedContent.value = content
  showDetailDialog.value = true
}

const viewContentById = async (contentId: string) => {
  try {
    const content = await contentStore.fetchContent(contentId)
    if (content) {
      selectedContent.value = content
      showDetailDialog.value = true
    }
  } catch (error) {
    ElMessage.error('获取内容详情失败')
  }
}

const editContent = (content: ContentItem) => {
  isEditMode.value = true
  editContentData.value = content
  editContentId.value = content.id
  showImportDialog.value = true
}

const deleteContent = async (id: string) => {
  try {
    await ElMessageBox.confirm('确定要删除这个内容吗？相关的内容块和复习计划也会被删除。', '提示', {
      type: 'warning',
    })
    await contentStore.deleteContent(id)
    ElMessage.success('删除成功')
  } catch {
    // 用户取消
  }
}

const handleSearch = async () => {
  if (!searchQuery.value.trim()) {
    clearSearch()
    return
  }
  searchLoading.value = true
  showSearchResults.value = true
  try {
    const results = await contentApi.searchContent(searchQuery.value.trim(), 10)
    searchResults.value = results
  } catch (error) {
    console.error('搜索失败:', error)
    searchResults.value = []
    ElMessage.error('搜索失败')
  } finally {
    searchLoading.value = false
  }
}

const clearSearch = () => {
  searchQuery.value = ''
  showSearchResults.value = false
  searchResults.value = []
}

const viewSearchResult = (contentId: string) => {
  viewContentById(contentId)
}

onMounted(() => {
  contentStore.fetchContents()
})
</script>

<style scoped>
.content-view {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.search-bar {
  margin-bottom: 20px;
}

.search-results {
  margin-bottom: 20px;
}

.search-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
  color: #606266;
  font-size: 14px;
}

.result-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.search-result-card {
  cursor: pointer;
  transition: all 0.3s;
}

.search-result-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.result-content h4 {
  margin: 0 0 8px 0;
  font-size: 15px;
  color: #303133;
}

.result-text {
  margin: 0 0 10px 0;
  color: #606266;
  font-size: 13px;
  line-height: 1.6;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.result-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.ml-5 {
  margin-left: 5px;
}
</style>
