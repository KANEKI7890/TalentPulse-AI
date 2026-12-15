import request, { TOKEN_STORAGE_KEY } from './request'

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

export interface AiChatMessage {
  role: 'user' | 'assistant'
  content: string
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

export interface AiStreamDoneEvent {
  type: 'done'
  log_id: number | null
  is_fallback: boolean
  latency_ms: number
  token_usage: number
}

export interface AiStreamCallbacks {
  onChunk: (text: string) => void
  onDone?: (meta: AiStreamDoneEvent) => void
  onError?: (err: Error) => void
}

async function streamSseRequest(
  path: string,
  body: unknown | null,
  callbacks: AiStreamCallbacks,
  signal?: AbortSignal,
): Promise<void> {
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

  if (response.status === 401) {
    localStorage.removeItem(TOKEN_STORAGE_KEY)
    window.location.href = '/login'
    throw new Error('登录状态已失效，请重新登录')
  }

  if (!response.ok) {
    let detail = `请求失败（HTTP ${response.status}）`
    try {
      const errJson = (await response.json()) as { detail?: string }
      if (errJson?.detail) detail = errJson.detail
    } catch {
      // ignore non-json error bodies
    }
    throw new Error(detail)
  }

  const reader = response.body?.getReader()
  if (!reader) {
    throw new Error('当前浏览器不支持流式响应读取')
  }

  const decoder = new TextDecoder('utf-8')
  let buffer = ''

  const processBlock = (block: string) => {
    const lines = block.split(/\r?\n/)
    for (const line of lines) {
      if (!line.startsWith('data:')) continue
      const raw = line.slice(5).trim()
      if (!raw) continue
      const parsed = JSON.parse(raw) as
        | { type: 'chunk'; content: string }
        | AiStreamDoneEvent
      if (parsed.type === 'chunk') {
        callbacks.onChunk(parsed.content)
      } else if (parsed.type === 'done') {
        callbacks.onDone?.(parsed)
      }
    }
  }

  try {
    while (true) {
      const { value, done } = await reader.read()
      if (value) {
        buffer += decoder.decode(value, { stream: !done })
        let boundary = buffer.indexOf('\n\n')
        while (boundary !== -1) {
          const eventBlock = buffer.slice(0, boundary)
          buffer = buffer.slice(boundary + 2)
          if (eventBlock.trim()) {
            processBlock(eventBlock)
          }
          boundary = buffer.indexOf('\n\n')
        }
      }
      if (done) {
        buffer += decoder.decode()
        if (buffer.trim()) {
          processBlock(buffer)
        }
        break
      }
    }
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError') {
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
