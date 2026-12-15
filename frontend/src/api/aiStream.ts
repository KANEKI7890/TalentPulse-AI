export interface AiChatMessage {
  role: 'user' | 'assistant'
  content: string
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

// Keep the transcript in the UI while sending only what AiChatRequest accepts.
export const AI_CHAT_TEXT_LIMIT = 2000
const AI_HISTORY_LIMIT = 20

export function prepareChatHistory(messages: readonly AiChatMessage[]): AiChatMessage[] {
  return messages
    .filter((message) => message.content.trim())
    .slice(-AI_HISTORY_LIMIT)
    .map(({ role, content }) => ({
      role,
      content: Array.from(content.trim()).slice(0, AI_CHAT_TEXT_LIMIT).join(''),
    }))
}

export async function readAdviceStream(
  body: ReadableStream<Uint8Array>,
  callbacks: AiStreamCallbacks,
): Promise<void> {
  const reader = body.getReader()
  const decoder = new TextDecoder('utf-8')
  let buffer = ''

  try {
    for (;;) {
      const { value, done } = await reader.read()
      if (done) throw new Error('流式连接提前结束，未收到完成通知')
      buffer += decoder.decode(value, { stream: true })

      let boundary: RegExpExecArray | null
      while ((boundary = /\r?\n\r?\n/.exec(buffer)) !== null) {
        const block = buffer.slice(0, boundary.index)
        buffer = buffer.slice(boundary.index + boundary[0].length)
        const data = block.split(/\r?\n/)
          .filter((line) => line.startsWith('data:'))
          .map((line) => line.slice(5).replace(/^ /, ''))
          .join('\n')
        if (!data.trim()) continue

        const event = JSON.parse(data) as Record<string, unknown> | null
        if (event?.type === 'chunk' && typeof event.content === 'string') {
          callbacks.onChunk(event.content)
        } else if (event?.type === 'done') {
          if (
            (event.log_id !== null && typeof event.log_id !== 'number') ||
            typeof event.is_fallback !== 'boolean' ||
            typeof event.latency_ms !== 'number' || typeof event.token_usage !== 'number'
          ) {
            throw new Error('流式完成通知格式有误')
          }
          callbacks.onDone?.({
            type: 'done', log_id: event.log_id, is_fallback: event.is_fallback,
            latency_ms: event.latency_ms, token_usage: event.token_usage,
          })
          return
        }
      }
    }
  } finally {
    await reader.cancel().catch(() => undefined)
    reader.releaseLock()
  }
}
