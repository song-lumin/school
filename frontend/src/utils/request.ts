import axios from 'axios'
import type { ApiResponse } from '@/types'
import { ElMessage } from 'element-plus'
import router from '@/router'

const request = axios.create({
  baseURL: '/api',
  timeout: 10000
})

// 错误提示：短时间内相同内容合并成一条，2 秒自动消失，不叠一屏
let authToastAt = 0
const toast = (message: string) => {
  ElMessage({ message, type: 'error', duration: 2000, grouping: true, showClose: true })
}
const toastAuth = () => {
  const now = Date.now()
  if (now - authToastAt < 3000) return
  authToastAt = now
  ElMessage({ message: '未登录或登录已过期', type: 'error', duration: 2000, grouping: true, showClose: true })
}

request.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

request.interceptors.response.use(
  (response): any => {
    const res: ApiResponse = response.data
    if (res.code === 200) {
      return res
    } else {
      toast(res.message || '请求失败')
      return Promise.reject(new Error(res.message || '请求失败'))
    }
  },
  (error) => {
    if (error.response) {
      const status = error.response.status
      const data = error.response.data

      if (status === 401) {
        toastAuth()
        localStorage.removeItem('token')
        localStorage.removeItem('user')
        router.push('/login')
      } else if (status === 403) {
        toast('权限不足')
      } else if (status === 404) {
        toast('请求的资源不存在')
      } else {
        toast(data?.message || '请求失败')
      }
    } else if (error.code === 'ECONNABORTED') {
      toast('响应超时，请稍后再试')
    } else {
      toast('网络错误，请检查网络连接')
    }
    return Promise.reject(error)
  }
)

export default request
