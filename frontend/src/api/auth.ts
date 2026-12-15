import request from './request'

export type UserRole = 'admin' | 'employee'

export interface HealthResponse {
  status: string
  database: string
  ml_model_ready: boolean
  employee_count: number
}

export interface EmployeeBrief {
  id: number
  emp_no: string
  name: string
  dept_id: number
  job_title: string
  job_level: string
}

export interface UserInfoResponse {
  id: number
  username: string
  role: UserRole | string
  employee_id: number | null
  is_active: boolean
  employee: EmployeeBrief | null
}

export interface LoginRequest {
  username: string
  password: string
}

export interface RegisterRequest {
  username: string
  password: string
  emp_no?: string | null
}

export interface TokenResponse {
  access_token: string
  token_type: string
  user: UserInfoResponse
}

export async function fetchHealthApi(): Promise<HealthResponse> {
  const { data } = await request.get<HealthResponse>('/health', {
    headers: { 'X-Silent-Error': 'true' },
  })
  return data
}

export async function loginApi(payload: LoginRequest): Promise<TokenResponse> {
  const { data } = await request.post<TokenResponse>('/auth/login', payload)
  return data
}

export async function registerApi(payload: RegisterRequest): Promise<UserInfoResponse> {
  const { data } = await request.post<UserInfoResponse>('/auth/register', payload)
  return data
}

export async function fetchMeApi(): Promise<UserInfoResponse> {
  const { data } = await request.get<UserInfoResponse>('/auth/me')
  return data
}
