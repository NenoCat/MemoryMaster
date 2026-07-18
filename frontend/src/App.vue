<template>
  <div class="app-container">
    <template v-if="isLoginPage">
      <router-view />
    </template>
    <template v-else>
      <el-container>
        <el-aside width="200px" class="sidebar">
          <div class="logo">
            <el-icon size="32" color="#FF6B6B"><Reading /></el-icon>
            <span>背书侠</span>
          </div>
          <el-menu
            :default-active="activeIndex"
            router
            class="nav-menu"
            background-color="#4ECDC4"
            text-color="#FFFFFF"
            active-text-color="#FFE66D"
          >
            <el-menu-item index="/">
              <el-icon><HomeFilled /></el-icon>
              <span>首页</span>
            </el-menu-item>
            <el-menu-item index="/chat">
              <el-icon><ChatDotRound /></el-icon>
              <span>AI 助手</span>
            </el-menu-item>
            <el-menu-item index="/content">
              <el-icon><Document /></el-icon>
              <span>内容库</span>
            </el-menu-item>
            <el-menu-item index="/training">
              <el-icon><Edit /></el-icon>
              <span>训练中心</span>
            </el-menu-item>
            <el-menu-item index="/review">
              <el-icon><Timer /></el-icon>
              <span>今日复习</span>
            </el-menu-item>
            <el-menu-item index="/anki-review">
              <el-icon><Tickets /></el-icon>
              <span>Anki 复习</span>
            </el-menu-item>
            <el-menu-item index="/history">
              <el-icon><List /></el-icon>
              <span>题目历史</span>
            </el-menu-item>
            <el-menu-item index="/profile">
              <el-icon><User /></el-icon>
              <span>学习画像</span>
            </el-menu-item>
          </el-menu>
        </el-aside>
        <el-container style="margin-left: 200px;">
          <el-header class="header">
            <div class="header-title">{{ $route.meta.title || '背书侠' }}</div>
            <div class="header-actions">
              <el-button type="primary" @click="startQuickTraining">
                <el-icon><VideoPlay /></el-icon>
                快速训练
              </el-button>
              <el-dropdown @command="handleUserCommand">
                <span class="user-info">
                  <el-icon><Avatar /></el-icon>
                  {{ userStore.displayName }}
                  <el-icon><ArrowDown /></el-icon>
                </span>
                <template #dropdown>
                  <el-dropdown-menu>
                    <el-dropdown-item command="profile">学习画像</el-dropdown-item>
                    <el-dropdown-item command="settings" disabled>账号设置</el-dropdown-item>
                    <el-dropdown-item divided command="logout">退出登录</el-dropdown-item>
                  </el-dropdown-menu>
                </template>
              </el-dropdown>
            </div>
          </el-header>
          <el-main class="main-content">
            <router-view />
          </el-main>
        </el-container>
      </el-container>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  HomeFilled, Document, Edit, Timer, User, List, Reading, VideoPlay,
  Avatar, ArrowDown, Tickets, ChatDotRound
} from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

const activeIndex = ref(route.path)
const isLoginPage = computed(() => route.path === '/login')

watch(() => route.path, (newPath) => {
  activeIndex.value = newPath
})

const startQuickTraining = () => {
  router.push('/training')
}

const handleUserCommand = async (command: string) => {
  if (command === 'profile') {
    router.push('/profile')
  } else if (command === 'logout') {
    try {
      await ElMessageBox.confirm('确定要退出登录吗？', '提示', {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      })
      userStore.logout()
      ElMessage.success('已退出登录')
      router.push('/login')
    } catch {
      // 用户取消
    }
  }
}
</script>

<style scoped>
.app-container {
  height: 100vh;
}

.sidebar {
  background: linear-gradient(180deg, #4ECDC4 0%, #44A08D 100%);
  color: #fff;
  position: fixed;
  left: 0;
  top: 0;
  bottom: 0;
  height: 100vh;
  z-index: 100;
}

.logo {
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  font-size: 20px;
  font-weight: bold;
  border-bottom: 1px solid rgba(255, 255, 255, 0.2);
}

.nav-menu {
  border-right: none;
}

.header {
  background-color: #fff;
  box-shadow: 0 1px 4px rgba(0, 21, 41, 0.08);
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.header-title {
  font-size: 18px;
  font-weight: 500;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 16px;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 6px;
  cursor: pointer;
  color: #606266;
  font-size: 14px;
  padding: 6px 12px;
  border-radius: 4px;
  transition: background-color 0.2s;
}

.user-info:hover {
  background-color: #f5f7fa;
}

.main-content {
  background: linear-gradient(135deg, #FFF5F5 0%, #FFF9E6 50%, #F0FFF4 100%);
  padding: 20px;
  overflow-y: auto;
  min-height: calc(100vh - 60px);
}
</style>
