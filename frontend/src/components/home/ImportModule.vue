<template>
  <el-card class="import-module">
    <template #header>
      <div class="card-header">
        <el-icon><Upload /></el-icon>
        <span>导入内容</span>
      </div>
    </template>
    <div class="import-options">
      <div class="import-box local-import" @click="goToImport">
        <div class="import-icon">
          <el-icon size="40" color="#FF9F43"><FolderOpened /></el-icon>
        </div>
        <h4>本地导入</h4>
        <p class="import-desc">从本地文件导入你的学习内容</p>
        <el-tag size="small" type="warning">支持文本/PDF</el-tag>
      </div>
    </div>
  </el-card>
</template>

<script setup lang="ts">
import { useRouter } from 'vue-router'
import { useContentStore } from '@/stores/content'

const router = useRouter()
const contentStore = useContentStore()

const goToImport = () => {
  router.push('/content')
}

const loadDemoContent = async () => {
  const demoContent = {
    title: '静夜思 - 李白',
    text: `床前明月光，疑是地上霜。
举头望明月，低头思故乡。

【注释】
1. 床：指井边栏杆。
2. 疑：怀疑。
3. 举头：抬头。

【译文】
明亮的月光洒在床前的窗户纸上，好像地上泛起了一层霜。我禁不住抬起头来，看那天窗外空中的一轮明月，不由得低头沉思，想起远方的家乡。`,
    tags: ['语文', '古诗词', '唐诗', '李白']
  }
  await contentStore.importContent(demoContent)
  router.push('/content')
}
</script>

<style scoped>
.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
}

.import-options {
  display: flex;
  gap: 20px;
}

.import-box {
  flex: 1;
  border: 2px dashed #dcdfe6;
  border-radius: 8px;
  padding: 20px;
  text-align: center;
  cursor: pointer;
  transition: all 0.3s;
}

.import-box:hover {
  border-color: #409eff;
  background-color: #f5f7fa;
}

.import-icon {
  margin-bottom: 10px;
}

.import-desc {
  color: #909399;
  font-size: 13px;
  margin: 8px 0;
}
</style>
