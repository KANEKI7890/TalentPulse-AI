import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import {
  fetchMeApi,
  loginApi,
  registerApi,
  type LoginRequest,
  type RegisterRequest,
  type UserInfoResponse,
} from '@/api/auth'
import { TOKEN_STORAGE_KEY } from '@/api/request'

export const useAuthStore = defineStore('auth', () => {
  const token = ref<string>(localStorage.getItem(TOKEN_STORAGE_KEY) || '')
  const user = ref<UserInfoResponse | null>(null)

  const isAuthenticated = computed(() => Boolean(token.value))
  const isAdmin = computed(() => user.value?.role === 'admin')
  const homePath = computed(() => (isAdmin.value ? '/dashboard' : '/my-portal'))

  function setToken(newToken: string) {
    token.value = newToken
    if (newToken) {
      localStorage.setItem(TOKEN_STORAGE_KEY, newToken)
    } else {
      localStorage.removeItem(TOKEN_STORAGE_KEY)
    }
  }

  async function login(payload: LoginRequest): Promise<UserInfoResponse> {
    const res = await loginApi(payload)
    setToken(res.access_token)
    user.value = res.user
    return res.user
  }

  async function register(payload: RegisterRequest): Promise<UserInfoResponse> {
    const cleanEmpNo = payload.emp_no?.trim()
    return registerApi({
      username: payload.username.trim(),
      password: payload.password,
      emp_no: cleanEmpNo ? cleanEmpNo : null,
    })
  }

  async function loadCurrentUser(): Promise<UserInfoResponse | null> {
    if (!token.value) {
      user.value = null
      return null
    }
    const me = await fetchMeApi()
    user.value = me
    return me
  }

  function logout() {
    setToken('')
    user.value = null
  }

  return {
    token,
    user,
    isAuthenticated,
    isAdmin,
    homePath,
    login,
    register,
    loadCurrentUser,
    logout,
  }
})
