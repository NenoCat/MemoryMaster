<template>
  <el-card class="stat-card">
    <template #header>
      <div class="card-header">
        <el-icon><component :is="icon" /></el-icon>
        <span>{{ title }}</span>
      </div>
    </template>
    <div class="stat-value">{{ value }}</div>
    <div class="stat-label">{{ label }}</div>
    <el-button :type="buttonType" @click="$router.push(route)" class="action-btn">
      {{ buttonText }}
    </el-button>
  </el-card>
</template>

<script setup lang="ts">
defineProps<{
  title: string
  value: string | number
  label: string
  route: string
  buttonText: string
  buttonType: 'primary' | 'success' | 'info' | 'warning' | 'danger'
  icon: string
}>()
</script>

<style scoped>
.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
}

.stat-value {
  font-size: 36px;
  font-weight: bold;
  color: #303133;
  margin: 10px 0;
}

.stat-label {
  color: #909399;
  margin-bottom: 15px;
}

.action-btn {
  width: 100%;
}
</style>
