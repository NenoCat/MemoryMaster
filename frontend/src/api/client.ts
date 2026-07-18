import axios, { type AxiosResponse, type AxiosError } from 'axios'
import { ElMessage } from 'element-plus'

let router: any = null

export function setApiRouter(r: any) {
  router = r
}

const axiosInstance = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

axiosInstance.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error: AxiosError) => {
    return Promise.reject(error)
  }
)

axiosInstance.interceptors.response.use(
  (response: AxiosResponse) => {
    return response.data
  },
  (error: AxiosError) => {
    const status = error.response?.status
    const message = (error.response?.data as any)?.detail || (error.response?.data as any)?.message || error.message || '请求失败'

    if (status === 401) {
      // Token 过期或无效，清除登录状态并跳转登录页
      localStorage.removeItem('token')
      localStorage.removeItem('user_info')
      ElMessage.error('登录已过期，请重新登录')
      const currentPath = router?.currentRoute?.value?.path || window.location.pathname
      if (currentPath !== '/login') {
        if (router) {
          router.push('/login')
        } else {
          window.location.href = '/login'
        }
      }
    } else {
      ElMessage.error(message)
    }
    return Promise.reject(error)
  }
)

// 自定义 apiClient，get/post 等方法直接返回 response.data 的类型
// 由于响应拦截器返回 response.data，需要使用类型断言
const apiClient = {
  get: <T>(url: string, config?: any): Promise<T> => axiosInstance.get(url, config) as unknown as Promise<T>,
  post: <T>(url: string, data?: any, config?: any): Promise<T> => axiosInstance.post(url, data, config) as unknown as Promise<T>,
  put: <T>(url: string, data?: any, config?: any): Promise<T> => axiosInstance.put(url, data, config) as unknown as Promise<T>,
  delete: <T>(url: string, config?: any): Promise<T> => axiosInstance.delete(url, config) as unknown as Promise<T>,
}

export { axiosInstance }
export default apiClient
