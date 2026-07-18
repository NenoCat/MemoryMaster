<template>
  <el-card>
    <template #header>
      <div class="card-header">
        <span>学习建议</span>
      </div>
    </template>
    <el-timeline>
      <el-timeline-item
        v-for="(suggestion, index) in suggestions"
        :key="index"
        :type="suggestion.type"
      >
        <h4>
          <el-icon class="icon">
            <component :is="suggestion.icon" />
          </el-icon>
          {{ suggestion.title }}
        </h4>
        <p>{{ suggestion.content }}</p>
      </el-timeline-item>
    </el-timeline>
  </el-card>
</template>

<script setup lang="ts">
interface Suggestion {
  title: string
  content: string
  type: 'primary' | 'success' | 'warning' | 'danger' | 'info'
  icon: string
}

defineProps<{
  suggestions: Suggestion[]
}>()
</script>

<style scoped>
.card-header {
  font-weight: 500;
}

.icon {
  margin-right: 6px;
  vertical-align: middle;
}

h4 {
  margin: 0 0 8px 0;
  font-size: 15px;
}

p {
  margin: 0;
  color: #606266;
  font-size: 14px;
  line-height: 1.6;
}
</style>
