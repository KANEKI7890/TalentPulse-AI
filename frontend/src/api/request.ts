import axios, { type AxiosError } from 'axios'
import { ElMessage } from 'element-plus'

export const TOKEN_STORAGE_KEY = 'tp_access_token'

interface ApiErrorBody {
  detail?: string | Array<{ msg?: string }>
}

const request = axios.create({
  baseURL: '/api',
  timeout: 15000,
})

request.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_STORAGE_KEY)
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

function extractErrorMessage(error: AxiosError<ApiErrorBody>): string {
  const detail = error.response?.data?.detail
  if (typeof detail === 'string' && detail.trim()) {
    return detail
  }
  if (Array.isArray(detail) && detail.length > 0) {
    return detail.map((item) => item.msg || '参数校验失败').join('；')
  }
  if (error.code === 'ECONNABORTED') {
    return '请求超时，请检查后端服务状态'
  }
  if (!error.response) {
    return '无法连接后端服务，请确认 FastAPI 服务已启动'
  }
  return `请求失败（HTTP ${error.response.status}）`
}

request.interceptors.response.use(
  (response) => response,
  (error: AxiosError<ApiErrorBody>) => {
    const statusCode = error.response?.status
    const requestUrl = error.config?.url ?? ''
    const silent = Boolean(error.config?.headers?.['X-Silent-Error'])
    const message = extractErrorMessage(error)

    if (statusCode === 401 && !requestUrl.endsWith('/auth/login')) {
      localStorage.removeItem(TOKEN_STORAGE_KEY)
      if (!silent) {
        ElMessage.error(message)
      }
      if (window.location.pathname !== '/login') {
        window.location.href = '/login'
      }
    } else if (!silent) {
      ElMessage.error(message)
    }

    return Promise.reject(error)
  },
)

export default request
