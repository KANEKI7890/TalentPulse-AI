import request, { TOKEN_STORAGE_KEY } from './request'
import { readAdviceStream, type AiChatMessage, type AiStreamCallbacks } from './aiStream'

export type { AiChatMessage, AiStreamCallbacks, AiStreamDoneEvent } from './aiStream'

export type AiSceneType = 'RETENTION_PLAN' | 'GROWTH_ADVICE' | 'QA_CHAT'

export interface AiRetentionWhatIf {
  employee_id?: number | null
  salary_delta_pct?: number
  overtime_delta_hours?: number
  project_delta?: number
  promotion_reset?: boolean
  satisfaction_boost?: number
}

export interface AiRetentionRequest {
  what_if?: AiRetentionWhatIf | null
  notes?: string | null
}

export interface AiChatRequest {
  question: string
  history: AiChatMessage[]
  employee_id?: number | null
}

export interface AiAdviceLogOut {
  id: number
  employee_id: number | null
  user_id: number
  scene_type: AiSceneType
  response_markdown: string
  model_name: string
  token_usage: number
  latency_ms: number
  created_at: string
  is_fallback: boolean
}

async function streamSseRequest(
  path: string,
  body: unknown | null,
  callbacks: AiStreamCallbacks,
  signal?: AbortSignal,
): Promise<void> {
  try {
    const token = localStorage.getItem(TOKEN_STORAGE_KEY) || ''
    const response = await fetch(`/api${path}`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: body !== null ? JSON.stringify(body) : undefined,
      signal,
    })
    if (signal?.aborted) return

    if (response.status === 401) {
      localStorage.removeItem(TOKEN_STORAGE_KEY)
      window.location.href = '/login'
      throw new Error('登录状态已失效，请重新登录')
    }
    if (!response.ok) {
      const errorBody = await response.json().catch(() => null) as { detail?: string | Array<{ msg?: string }> } | null
      const detail = errorBody?.detail
      const message = Array.isArray(detail) ? detail.map(({ msg }) => msg || '参数校验失败').join('；') : detail
      throw new Error(message || `请求失败（HTTP ${response.status}）`)
    }
    if (!response.body) throw new Error('当前浏览器不支持流式响应读取')
    await readAdviceStream(response.body, callbacks)
  } catch (err) {
    if (signal?.aborted || (err instanceof DOMException && err.name === 'AbortError')) {
      return
    }
    const normalized = err instanceof Error ? err : new Error('流式连接中断')
    callbacks.onError?.(normalized)
    throw normalized
  }
}

export function streamRetentionPlanApi(
  employeeId: number,
  payload: AiRetentionRequest,
  callbacks: AiStreamCallbacks,
  signal?: AbortSignal,
): Promise<void> {
  return streamSseRequest(`/ai/retention-plan/${employeeId}`, payload, callbacks, signal)
}

export function streamGrowthAdviceApi(
  callbacks: AiStreamCallbacks,
  signal?: AbortSignal,
): Promise<void> {
  return streamSseRequest('/ai/growth-advice', null, callbacks, signal)
}

export function streamAiChatApi(
  payload: AiChatRequest,
  callbacks: AiStreamCallbacks,
  signal?: AbortSignal,
): Promise<void> {
  return streamSseRequest('/ai/chat', payload, callbacks, signal)
}

export async function fetchAiLogsApi(params?: {
  employee_id?: number
  scene_type?: AiSceneType
  limit?: number
  offset?: number
}): Promise<AiAdviceLogOut[]> {
  const { data } = await request.get<AiAdviceLogOut[]>('/ai/logs', { params })
  return data
}
