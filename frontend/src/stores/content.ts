import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { contentApi } from '@/api/content'
import type { ContentItem, ImportContentRequest } from '@/types'

export const useContentStore = defineStore('content', () => {
  const contents = ref<ContentItem[]>([])
  const currentContent = ref<ContentItem | null>(null)
  const loading = ref(false)

  const contentList = computed(() => contents.value)

  const fetchContents = async () => {
    loading.value = true
    try {
      const data = await contentApi.getContentList()
      contents.value = data || []
    } catch (error) {
      console.error('Failed to fetch contents:', error)
      contents.value = []
    } finally {
      loading.value = false
    }
  }

  const fetchContent = async (id: string) => {
    loading.value = true
    try {
      const data = await contentApi.getContent(id)
      currentContent.value = data
      return data
    } catch (error) {
      console.error('Failed to fetch content:', error)
      return null
    } finally {
      loading.value = false
    }
  }

  const importContent = async (data: ImportContentRequest) => {
    loading.value = true
    try {
      const result = await contentApi.importContent(data)
      await fetchContents()
      return result
    } finally {
      loading.value = false
    }
  }

  const deleteContent = async (id: string) => {
    await contentApi.deleteContent(id)
    contents.value = contents.value.filter(c => c.id !== id)
  }

  const updateContent = async (id: string, data: Partial<ContentItem> & { text?: string; file_type?: string; file_content?: string; pages?: string[] }) => {
    loading.value = true
    try {
      const result = await contentApi.updateContent(id, data)
      const index = contents.value.findIndex(c => c.id === id)
      if (index !== -1) {
        contents.value[index] = result
      }
      return result
    } finally {
      loading.value = false
    }
  }

  return {
    contents,
    currentContent,
    loading,
    contentList,
    fetchContents,
    fetchContent,
    importContent,
    deleteContent,
    updateContent,
  }
})
