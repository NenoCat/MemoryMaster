<template>
  <el-row :gutter="16">
    <el-col :span="6" v-for="mode in trainingModes" :key="mode.value">
      <el-card
        class="mode-card"
        :class="{ 'mode-card--selected': selectedMode === mode.value }"
        shadow="hover"
        @click="$emit('select', mode.value)"
      >
        <div class="mode-icon">
          <el-icon size="32" :color="mode.color">
            <component :is="mode.icon" />
          </el-icon>
        </div>
        <h4>{{ mode.label }}</h4>
        <p class="mode-desc">{{ mode.description }}</p>
        <el-tag :type="mode.tagType" size="small">{{ mode.tag }}</el-tag>
      </el-card>
    </el-col>
  </el-row>
</template>

<script setup lang="ts">
import type { TrainingMode } from '@/types'

defineProps<{
  selectedMode: string
  trainingModes: TrainingMode[]
}>()

defineEmits<{
  select: [mode: 'fill_blank' | 'choice' | 'wrong_book' | 'voice']
}>()
</script>

<style scoped>
.mode-card {
  text-align: center;
  cursor: pointer;
  transition: all 0.3s;
  margin-bottom: 16px;
  border: 2px solid transparent;
  padding: 12px;
}

.mode-card:hover {
  transform: translateY(-3px);
}

.mode-card--selected {
  border-color: #409EFF;
  background-color: #f0f9ff;
}

.mode-card h4 {
  margin: 8px 0;
  font-size: 14px;
}

.mode-icon {
  margin-bottom: 8px;
}

.mode-desc {
  color: #606266;
  margin: 6px 0;
  min-height: 32px;
  font-size: 12px;
  line-height: 1.4;
}
</style>
