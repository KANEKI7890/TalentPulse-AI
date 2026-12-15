<script setup lang="ts">
import { computed } from 'vue'
import { Marked, Renderer, type Tokens } from 'marked'

const props = withDefaults(
  defineProps<{
    content: string
    streaming?: boolean
  }>(),
  {
    streaming: false,
  },
)

const HTML_ESCAPE: Record<string, string> = {
  '&': '&amp;',
  '<': '&lt;',
  '>': '&gt;',
  '"': '&quot;',
  "'": '&#39;',
}

function escapeHtml(raw: string): string {
  return raw.replace(/[&<>"']/g, (ch) => HTML_ESCAPE[ch] ?? ch)
}

function isSafeUrl(href: string): boolean {
  const trimmed = href.trim()
  if (trimmed.startsWith('#') || trimmed.startsWith('/')) {
    return true
  }
  try {
    const parsed = new URL(trimmed)
    return ['http:', 'https:', 'mailto:'].includes(parsed.protocol)
  } catch {
    return false
  }
}

const safeRenderer = new Renderer()
safeRenderer.html = ({ text }: Tokens.HTML | Tokens.Tag) => escapeHtml(text)
safeRenderer.image = ({ text }: Tokens.Image) => `[图片: ${escapeHtml(text || '无描述')}]`
safeRenderer.link = function ({ href, title, tokens }: Tokens.Link) {
  const label = this.parser.parseInline(tokens)
  if (!href || !isSafeUrl(href)) {
    return label
  }
  const safeHref = escapeHtml(href)
  const titleAttr = title ? ` title="${escapeHtml(title)}"` : ''
  return `<a href="${safeHref}"${titleAttr} target="_blank" rel="noopener noreferrer">${label}</a>`
}

const markdownEngine = new Marked({
  gfm: true,
  breaks: true,
  renderer: safeRenderer,
})

const renderedHtml = computed(() => {
  if (!props.content.trim()) {
    return ''
  }
  return markdownEngine.parse(props.content) as string
})
</script>

<template>
  <div class="markdown-wrap">
    <!-- eslint-disable-next-line vue/no-v-html -->
    <div class="tp-prose" v-html="renderedHtml" />
    <span v-if="streaming" class="stream-cursor" aria-label="生成中" />
  </div>
</template>

<style scoped>
.markdown-wrap {
  position: relative;
}

.stream-cursor {
  display: inline-block;
  width: 8px;
  height: 15px;
  margin-left: 3px;
  vertical-align: text-bottom;
  background-color: var(--tp-primary);
  border-radius: 2px;
  animation: cursor-blink 0.9s steps(2, start) infinite;
}

@keyframes cursor-blink {
  to {
    opacity: 0;
  }
}

.tp-prose :deep(a) {
  color: var(--tp-primary);
  text-decoration: underline;
  text-underline-offset: 3px;
}
</style>
