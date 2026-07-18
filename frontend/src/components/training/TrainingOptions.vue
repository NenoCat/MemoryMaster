<template>
  <div class="training-options">
    <h4>训练选项</h4>
    <el-form :model="options" label-width="100px">
      <el-form-item label="内容来源">
        <el-radio-group v-model="options.source">
          <el-radio value="all">全部内容</el-radio>
          <el-radio value="selected">选择内容</el-radio>
        </el-radio-group>
      </el-form-item>
      <el-form-item label="选择内容" v-if="options.source === 'selected'">
        <el-button type="primary" plain @click="$emit('openContentDialog')">
          <el-icon><Document /></el-icon>
          {{ selectedContentCount > 0 ? `已选择 ${selectedContentCount} 项内容` : '点击选择内容' }}
        </el-button>
      </el-form-item>
      <el-form-item label="题目数量">
        <el-slider v-model="options.questionCount" :min="1" :max="50" :step="5" show-stops />
      </el-form-item>
    </el-form>
  </div>
</template>

<script setup lang="ts">
interface TrainingOptionsData {
  source: string
  questionCount: number
}

defineProps<{
  options: TrainingOptionsData
  selectedContentCount: number
}>()

defineEmits<{
  openContentDialog: []
}>()
</script>

<style scoped>
.training-options {
  margin-top: 30px;
  padding: 20px;
  background-color: #f5f7fa;
  border-radius: 8px;
}

.training-options h4 {
  margin-bottom: 20px;
  font-size: 16px;
}
</style>
