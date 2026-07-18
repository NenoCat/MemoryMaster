import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import apiClient, { axiosInstance } from '@/api/client'

export interface UserInfo {
  id: string
  username: string
  email: string
  nickname?: string
  created_at: string
}

export const useUserStore = defineStore('user', () => {
  // State
  const token = ref<string>(localStorage.getItem('token') || '')
  const userInfo = ref<UserInfo | null>(null)
  const loading = ref(false)

  // Getters
  const isAuthenticated = computed(() => !!token.value)
  const displayName = computed(() => userInfo.value?.nickname || userInfo.value?.username || '访客')

  // Actions
  const setToken = (newToken: string) => {
    token.value = newToken
    localStorage.setItem('token', newToken)
  }

  const clearAuth = () => {
    token.value = ''
    userInfo.value = null
    localStorage.removeItem('token')
    localStorage.removeItem('user_info')
  }

  const login = async (username: string, password: string) => {
    loading.value = true
    try {
      // OAuth2 密码模式使用 form-data
      const formData = new URLSearchParams()
      formData.append('username', username)
      formData.append('password', password)

      const response = await axiosInstance.post('/auth/login', formData, {
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded',
        },
      })

      const data = response as any
      setToken(data.access_token)
      await fetchUserInfo()
      return { success: true }
    } catch (error: any) {
      const message = error.response?.data?.detail || '登录失败'
      return { success: false, message }
    } finally {
      loading.value = false
    }
  }

  const register = async (username: string, password: string, email: string, nickname?: string) => {
    loading.value = true
    try {
      await apiClient.post('/auth/register', {
        username,
        password,
        email,
        nickname: nickname || username,
      })
      return { success: true }
    } catch (error: any) {
      const message = error.response?.data?.detail || '注册失败'
      return { success: false, message }
    } finally {
      loading.value = false
    }
  }

  const fetchUserInfo = async () => {
    if (!token.value) return
    try {
      const data = await apiClient.get<UserInfo>('/auth/me')
      userInfo.value = data
      localStorage.setItem('user_info', JSON.stringify(data))
    } catch (error: any) {
      if (error.response?.status === 401) {
        clearAuth()
      }
    }
  }

  const logout = () => {
    clearAuth()
  }

  const changePassword = async (oldPassword: string, newPassword: string) => {
    try {
      await apiClient.post('/auth/change-password', {
        old_password: oldPassword,
        new_password: newPassword,
      })
      return { success: true }
    } catch (error: any) {
      const message = error.response?.data?.detail || '修改密码失败'
      return { success: false, message }
    }
  }

  const updateProfile = async (nickname: string, email: string) => {
    try {
      const data = await apiClient.put<UserInfo>('/auth/me', { nickname, email })
      userInfo.value = data
      localStorage.setItem('user_info', JSON.stringify(data))
      return { success: true }
    } catch (error: any) {
      const message = error.response?.data?.detail || '更新信息失败'
      return { success: false, message }
    }
  }

  // 初始化：从 localStorage 恢复用户信息
  const init = () => {
    const savedUser = localStorage.getItem('user_info')
    if (savedUser) {
      try {
        userInfo.value = JSON.parse(savedUser)
      } catch {
        localStorage.removeItem('user_info')
      }
    }
  }

  return {
    token,
    userInfo,
    loading,
    isAuthenticated,
    displayName,
    login,
    register,
    logout,
    fetchUserInfo,
    changePassword,
    updateProfile,
    init,
  }
})
