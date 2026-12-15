import assert from 'node:assert/strict'
import { test } from 'node:test'
import { prepareChatHistory, readAdviceStream } from '../src/api/aiStream.ts'

function messageStream(text, byteCount = 1) {
  const bytes = new TextEncoder().encode(text)
  let offset = 0
  return new ReadableStream({
    pull(controller) {
      if (offset >= bytes.length) {
        controller.close()
        return
      }
      controller.enqueue(bytes.subarray(offset, offset + byteCount))
      offset += byteCount
    },
  })
}

test('decodes Chinese text and CRLF frames split across network chunks', async () => {
  const body = messageStream(
    ': keepalive\r\n\r\n' +
    'data: {"type":"chunk",\r\ndata: "content":"工作建议"}\r\n\r\n' +
    'data: {"type":"done","log_id":3,"is_fallback":false,"latency_ms":40,"token_usage":12}\r\n\r\n',
  )
  const text = []
  const completed = []
  await readAdviceStream(body, { onChunk: (value) => text.push(value), onDone: (event) => completed.push(event) })
  assert.deepEqual(text, ['工作建议'])
  assert.equal(completed.length, 1)
  assert.equal(completed[0].log_id, 3)
  assert.equal(body.locked, false)
})

test('reports a premature close instead of presenting a partial answer as finished', async () => {
  const body = messageStream('data: {"type":"chunk","content":"部分回复"}\n\n', 10)
  const chunks = []
  await assert.rejects(readAdviceStream(body, { onChunk: (chunk) => chunks.push(chunk) }), /未收到完成通知/)
  assert.deepEqual(chunks, ['部分回复'])
  assert.equal(body.locked, false)
})

test('sendable history excludes blank messages and caps rounds and Unicode length', () => {
  const messages = Array.from({ length: 25 }, (_, index) => ({ role: 'user', content: `Q${index}` }))
  messages.push({ role: 'assistant', content: '   ' }, { role: 'assistant', content: '😀'.repeat(2001) })
  const result = prepareChatHistory(messages)
  assert.equal(result.length, 20)
  assert.equal(result[0].content, 'Q6')
  assert.equal(result.at(-1).content, '😀'.repeat(2000))
  assert.equal(messages.length, 27)
})
