<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  Clock,
  CopyDocument,
  Delete,
  Promotion,
  VideoPause,
} from '@element-plus/icons-vue'
import LiquidGlass from '@/components/LiquidGlass.vue'
import MarkdownView from '@/components/MarkdownView.vue'
import {
  fetchAiLogsApi,
  streamAiChatApi,
  streamGrowthAdviceApi,
  streamRetentionPlanApi,
  type AiAdviceLogOut,
  type AiChatMessage,
  type AiRetentionWhatIf,
  type AiStreamDoneEvent,
} from '@/api/ai'
import { AI_CHAT_TEXT_LIMIT, prepareChatHistory } from '@/api/aiStream'
import {
  getEmployeeDetailApi,
  listEmployeesApi,
  type EmployeeAdminOut,
} from '@/api/employees'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const authStore = useAuthStore()

const modeTab = ref<'retention' | 'growth' | 'chat'>(
  authStore.isAdmin ? 'retention' : 'growth',
)

const employeeOptions = ref<EmployeeAdminOut[]>([])
const selectedEmpId = ref<number | undefined>(undefined)
const attachedWhatIf = ref<AiRetentionWhatIf | null>(null)
const notes = ref('')

const docMarkdown = ref('')
const docStreaming = ref(false)
const docMeta = ref<AiStreamDoneEvent | null>(null)
let docController: AbortController | null = null

const chatEmpId = ref<number | undefined>(undefined)
const chatInput = ref('')
const chatStreaming = ref(false)
const chatMessages = ref<Array<AiChatMessage & { meta?: AiStreamDoneEvent }>>([])
let chatController: AbortController | null = null

const logsDrawerOpen = ref(false)
const logsLoading = ref(false)
const logs = ref<AiAdviceLogOut[]>([])
const activeLogPreview = ref<AiAdviceLogOut | null>(null)

const quickPrompts = computed(() =>
  authStore.isAdmin
    ? [
        '哪个研发部门高风险人数最多？应优先排查哪些指标？',
        '当前团队高风险成员的共性特征有哪些？给出管理改善建议。',
        '如果对高风险核心骨干减负并调整排期，通常应如何设计30天跟进机制？',
      ]
    : [
        '结合我最近的工作负载指标，如何平衡项目交付与休息调休？',
        '我接下来可以如何安排技术成长与培训学习节奏？',
        '日常开发中怎样做好交付复盘以提升工程质量？',
      ],
)

const whatIfSummary = computed(() => {
  const w = attachedWhatIf.value
  if (!w) return ''
  const parts: string[] = []
  if (w.salary_delta_pct) parts.push(`调薪 ${w.salary_delta_pct >= 0 ? '+' : ''}${w.salary_delta_pct}%`)
  if (w.overtime_delta_hours)
    parts.push(`加班 ${w.overtime_delta_hours >= 0 ? '+' : ''}${w.overtime_delta_hours}h`)
  if (w.project_delta) parts.push(`项目 ${w.project_delta >= 0 ? '+' : ''}${w.project_delta}`)
  if (w.promotion_reset) parts.push('晋升重置')
  if (w.satisfaction_boost) parts.push(`满意度 +${w.satisfaction_boost.toFixed(2)}`)
  return parts.join(' · ')
})

async function loadEmployeesForAdmin() {
  if (!authStore.isAdmin) return
  const res = await listEmployeesApi({ page: 1, page_size: 100 })
  employeeOptions.value = res.items

  const qEmpId = Number(route.query.empId)
  if (Number.isInteger(qEmpId) && qEmpId > 0) {
    if (!employeeOptions.value.some((e) => e.id === qEmpId)) {
      const target = await getEmployeeDetailApi(qEmpId).catch(() => null)
      if (target) employeeOptions.value.unshift(target)
    }
    selectedEmpId.value = qEmpId
  } else if (employeeOptions.value.length > 0) {
    const highRisk = employeeOptions.value.find(
      (e) => e.latest_prediction?.risk_level === 'HIGH',
    )
    selectedEmpId.value = (highRisk ?? employeeOptions.value[0]).id
  }
}

function hydrateQueryScenario() {
  if (!authStore.isAdmin) return
  if (route.query.tab === 'chat') {
    modeTab.value = 'chat'
  }
  const salaryDelta = Number(route.query.salaryDelta ?? 0)
  const overtimeDelta = Number(route.query.overtimeDelta ?? 0)
  const projectDelta = Number(route.query.projectDelta ?? 0)
  const promotionReset = route.query.promotionReset === '1'
  const satisfactionBoost = Number(route.query.satisfactionBoost ?? 0)

  if (
    salaryDelta ||
    overtimeDelta ||
    projectDelta ||
    promotionReset ||
    satisfactionBoost
  ) {
    attachedWhatIf.value = {
      salary_delta_pct: salaryDelta,
      overtime_delta_hours: overtimeDelta,
      project_delta: projectDelta,
      promotion_reset: promotionReset,
      satisfaction_boost: satisfactionBoost,
    }
  }
}

async function generateDocument() {
  if (docStreaming.value) return
  docMarkdown.value = ''
  docMeta.value = null
  docStreaming.value = true
  const controller = new AbortController()
  docController = controller

  const callbacks = {
    onChunk: (text: string) => {
      if (docController === controller) docMarkdown.value += text
    },
    onDone: (meta: AiStreamDoneEvent) => {
      if (docController === controller) docMeta.value = meta
    },
  }

  try {
    if (authStore.isAdmin) {
      if (!selectedEmpId.value) {
        ElMessage.warning('请先选择面谈对象员工')
        return
      }
      await streamRetentionPlanApi(
        selectedEmpId.value,
        {
          what_if: attachedWhatIf.value
            ? { ...attachedWhatIf.value, employee_id: selectedEmpId.value }
            : null,
          notes: notes.value.trim() || null,
        },
        callbacks,
        controller.signal,
      )
    } else {
      await streamGrowthAdviceApi(callbacks, controller.signal)
    }
  } catch (err) {
    if (docController === controller) ElMessage.error(err instanceof Error ? err.message : '生成失败')
  } finally {
    if (docController === controller) {
      docStreaming.value = false
      docController = null
    }
  }
}

function stopDocStream() {
  docController?.abort()
  docController = null
  docStreaming.value = false
}

async function copyMarkdown() {
  if (!docMarkdown.value.trim()) return
  try {
    await navigator.clipboard.writeText(docMarkdown.value)
    ElMessage.success('已复制 Markdown 正文到剪贴板')
  } catch {
    ElMessage.error('当前页面无法访问剪贴板，请手动复制正文')
  }
}

async function sendChat(presetText?: string) {
  const question = (presetText ?? chatInput.value).trim()
  if (!question || chatStreaming.value) return

  const historyPayload = prepareChatHistory(chatMessages.value.filter((message) => message.role === 'user' || message.meta))
  chatMessages.value.push({ role: 'user', content: question })
  if (!presetText) chatInput.value = ''

  chatMessages.value.push({ role: 'assistant', content: '' })
  const assistant = chatMessages.value[chatMessages.value.length - 1]
  chatStreaming.value = true
  const controller = new AbortController()
  chatController = controller

  try {
    await streamAiChatApi(
      {
        question,
        history: historyPayload,
        employee_id: authStore.isAdmin ? (chatEmpId.value ?? null) : null,
      },
      {
        onChunk: (text) => {
          if (chatController === controller) assistant.content += text
        },
        onDone: (meta) => {
          if (chatController === controller) assistant.meta = meta
        },
      },
      controller.signal,
    )
  } catch (err) {
    if (chatController === controller) {
      ElMessage.error(err instanceof Error ? err.message : '对话请求失败')
      if (!assistant.content) assistant.content = '请求未完成，请重试。'
    }
  } finally {
    if (chatController === controller) {
      chatStreaming.value = false
      chatController = null
    }
  }
}

function stopChatStream() {
  chatController?.abort()
  if (chatController) {
    const lastMessage = chatMessages.value[chatMessages.value.length - 1]
    if (lastMessage?.role === 'assistant' && !lastMessage.content) lastMessage.content = '已停止生成。'
  }
  chatController = null
  chatStreaming.value = false
}

async function openLogsDrawer() {
  logsDrawerOpen.value = true
  logsLoading.value = true
  try {
    logs.value = await fetchAiLogsApi({ limit: 30 })
    activeLogPreview.value = logs.value[0] ?? null
  } finally {
    logsLoading.value = false
  }
}

function sceneLabel(scene: AiAdviceLogOut['scene_type']): string {
  if (scene === 'RETENTION_PLAN') return '1v1 留任方案'
  if (scene === 'GROWTH_ADVICE') return '个人成长建议'
  return 'AI 数据问答'
}

onMounted(async () => {
  hydrateQueryScenario()
  await loadEmployeesForAdmin()
})

onBeforeUnmount(() => {
  stopDocStream()
  stopChatStream()
})
</script>

<template>
  <div class="advisor-wrap">
    <LiquidGlass
      :radius="999"
      :bevel-depth="10"
      :scale="24"
      :aberration="1.5"
      :frost="12"
      :tint="0.56"
    >
      <div class="advisor-bar">
        <el-segmented
          v-model="modeTab"
          :options="
            authStore.isAdmin
              ? [
                  { label: '1v1 留任面谈方案', value: 'retention' },
                  { label: '团队人才数据对话', value: 'chat' },
                ]
              : [
                  { label: '个人成长与工作平衡建议', value: 'growth' },
                  { label: '个人成长问答', value: 'chat' },
                ]
          "
        />
        <el-button size="small" :icon="Clock" @click="openLogsDrawer">历史诊断记录</el-button>
      </div>
    </LiquidGlass>

    <section v-if="modeTab === 'retention' || modeTab === 'growth'" class="cirrus-sheet doc-studio">
      <div class="cirrus-sheet-header doc-controls">
        <template v-if="authStore.isAdmin">
          <div class="admin-controls">
            <el-select
              v-model="selectedEmpId"
              filterable
              placeholder="选择要面谈的员工"
              style="width: 265px"
            >
              <el-option
                v-for="e in employeeOptions"
                :key="e.id"
                :label="`${e.name} (${e.emp_no}) · ${e.dept_name}${
                  e.latest_prediction ? ` · ${e.latest_prediction.risk_level}` : ''
                }`"
                :value="e.id"
              />
            </el-select>
            <el-input
              v-model="notes"
              :maxlength="AI_CHAT_TEXT_LIMIT"
              placeholder="可选：补充主管面谈背景备注（如近期项目压力、调岗意向）"
              clearable
              style="flex: 1; min-width: 240px"
            />
          </div>
        </template>
        <template v-else>
          <div>
            <h2 class="cirrus-sheet-title">个人效能与工作平衡建议生成</h2>
            <div class="cirrus-sheet-sub">基于个人近期工作强度与部门基线生成结构化成长指引</div>
          </div>
        </template>

        <div class="doc-btns">
          <el-button
            v-if="docStreaming"
            type="danger"
            plain
            :icon="VideoPause"
            @click="stopDocStream"
          >
            停止生成
          </el-button>
          <el-button v-else type="primary" :icon="Promotion" @click="generateDocument">
            {{ authStore.isAdmin ? '生成留任面谈方案' : '生成个人成长建议' }}
          </el-button>
          <el-button v-if="docMarkdown" plain :icon="CopyDocument" @click="copyMarkdown">
            复制
          </el-button>
        </div>
      </div>

      <div v-if="authStore.isAdmin && whatIfSummary" class="whatif-strip">
        <span>已附加 What-If 仿真参数：<strong class="tp-mono">{{ whatIfSummary }}</strong></span>
        <el-button link type="primary" size="small" @click="attachedWhatIf = null">清除</el-button>
      </div>

      <div class="cirrus-sheet-body doc-canvas">
        <MarkdownView v-if="docMarkdown" :content="docMarkdown" :streaming="docStreaming" />
        <el-empty
          v-else
          :description="
            authStore.isAdmin
              ? '点击「生成留任面谈方案」，系统将融合 ML 归因与 DeepSeek 流式输出可执行的 1v1 沟通方案'
              : '点击「生成个人成长建议」，系统将结合你的工时、培训与交付指标给出平衡建议'
          "
        />
      </div>

      <div v-if="docMeta" class="doc-footer tp-mono">
        <span>生成来源：{{ docMeta.is_fallback ? '本地规则兜底模板' : 'DeepSeek 大模型流式生成' }}</span>
        <span>耗时：{{ docMeta.latency_ms }} ms</span>
        <span>Token：{{ docMeta.token_usage }}</span>
        <span v-if="docMeta.log_id">归档 ID：#{{ docMeta.log_id }}</span>
      </div>
    </section>

    <section v-else class="cirrus-sheet chat-studio">
      <div class="cirrus-sheet-header">
        <div class="chat-head-left">
          <h2 class="cirrus-sheet-title">
            {{ authStore.isAdmin ? '研发团队人才数据分析问答' : '个人成长与发展问答' }}
          </h2>
          <el-select
            v-if="authStore.isAdmin"
            v-model="chatEmpId"
            filterable
            clearable
            size="small"
            placeholder="可选：聚焦某位员工"
            style="width: 220px"
          >
            <el-option
              v-for="e in employeeOptions"
              :key="e.id"
              :label="`${e.name} (${e.emp_no})`"
              :value="e.id"
            />
          </el-select>
        </div>
        <el-button
          size="small"
          plain
          :icon="Delete"
          :disabled="chatStreaming || chatMessages.length === 0"
          @click="chatMessages = []"
        >
          清空对话
        </el-button>
      </div>

      <div class="chat-body">
        <div v-if="chatMessages.length === 0" class="chat-empty">
          <div class="chat-empty-title">你可以基于系统实时数据直接提问：</div>
          <div class="prompt-chips">
            <button
              v-for="q in quickPrompts"
              :key="q"
              type="button"
              class="prompt-chip"
              @click="sendChat(q)"
            >
              {{ q }}
            </button>
          </div>
        </div>

        <div v-else class="message-list">
          <div
            v-for="(msg, idx) in chatMessages"
            :key="idx"
            class="msg-row"
            :class="msg.role === 'user' ? 'is-user' : 'is-ai'"
          >
            <div class="msg-bubble">
              <div v-if="msg.role === 'user'" class="user-text">{{ msg.content }}</div>
              <template v-else>
                <MarkdownView
                  :content="msg.content"
                  :streaming="chatStreaming && idx === chatMessages.length - 1"
                />
                <div v-if="msg.meta" class="msg-meta tp-mono">
                  {{ msg.meta.is_fallback ? '本地兜底' : 'DeepSeek' }} · {{ msg.meta.latency_ms }} ms
                </div>
              </template>
            </div>
          </div>
        </div>
      </div>

      <div class="composer-wrap">
        <LiquidGlass
          :radius="999"
          :bevel-depth="10"
          :scale="22"
          :aberration="1.4"
          :frost="12"
          :tint="0.65"
        >
          <div class="chat-input-bar">
            <el-input
              v-model="chatInput"
              :maxlength="AI_CHAT_TEXT_LIMIT"
              placeholder="输入问题，按 Enter 发送..."
              :disabled="chatStreaming"
              @keyup.enter="sendChat()"
            />
            <el-button v-if="chatStreaming" type="danger" plain :icon="VideoPause" @click="stopChatStream">
              停止
            </el-button>
            <el-button v-else type="primary" :icon="Promotion" @click="sendChat()">发送</el-button>
          </div>
        </LiquidGlass>
      </div>
    </section>

    <el-drawer v-model="logsDrawerOpen" title="历史 AI 诊断与问答记录" size="680px">
      <div v-loading="logsLoading" class="logs-layout">
        <div class="logs-list">
          <button
            v-for="item in logs"
            :key="item.id"
            type="button"
            class="log-item"
            :class="{ 'is-active': activeLogPreview?.id === item.id }"
            @click="activeLogPreview = item"
          >
            <div class="log-top">
              <span class="scene-pill">{{ sceneLabel(item.scene_type) }}</span>
              <span class="tp-mono log-id">#{{ item.id }}</span>
            </div>
            <div class="log-meta tp-mono">
              {{ item.is_fallback ? '本地兜底' : item.model_name }} · {{ item.latency_ms }}ms
            </div>
          </button>
          <el-empty v-if="!logsLoading && logs.length === 0" description="暂无历史记录" :image-size="56" />
        </div>
        <div class="log-preview">
          <MarkdownView v-if="activeLogPreview" :content="activeLogPreview.response_markdown" />
          <el-empty v-else description="选择一条记录查看正文" :image-size="60" />
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<style scoped>
.advisor-wrap {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.advisor-bar {
  padding: 10px 14px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;
}

.doc-controls {
  flex-wrap: wrap;
}

.admin-controls {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  flex: 1;
}

.doc-btns {
  display: flex;
  gap: 8px;
}

.whatif-strip {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 24px;
  background: var(--cirrus-sky-soft);
  border-bottom: 1px solid var(--cirrus-sky-border);
  font-size: 12.5px;
  color: #0369a1;
}

.doc-canvas {
  min-height: 400px;
}

.doc-footer {
  padding: 12px 24px;
  border-top: 1px solid var(--cirrus-hairline);
  background: rgba(248, 250, 252, 0.55);
  border-bottom-left-radius: 24px;
  border-bottom-right-radius: 24px;
  display: flex;
  flex-wrap: wrap;
  gap: 18px;
  font-size: 12px;
  color: var(--cirrus-ink-muted);
}

.chat-studio {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 196px);
  min-height: 480px;
}

.chat-head-left {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.chat-body {
  flex: 1;
  overflow-y: auto;
  padding: 20px 24px;
}

.chat-empty {
  max-width: 680px;
  margin: 24px auto;
}

.chat-empty-title {
  font-size: 13.5px;
  color: var(--cirrus-ink-secondary);
  margin-bottom: 12px;
}

.prompt-chips {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.prompt-chip {
  text-align: left;
  padding: 12px 16px;
  border-radius: 18px;
  border: 1px solid rgba(255, 255, 255, 0.92);
  background: rgba(255, 255, 255, 0.72);
  color: var(--cirrus-ink);
  font-size: 13px;
  cursor: pointer;
  transition: border-color 140ms ease, background-color 140ms ease, transform 140ms ease;
}

.prompt-chip:hover {
  border-color: var(--cirrus-sky-border);
  background: #ffffff;
  transform: translateY(-1px);
}

.message-list {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.msg-row {
  display: flex;
}

.msg-row.is-user {
  justify-content: flex-end;
}

.msg-row.is-ai {
  justify-content: flex-start;
}

.msg-bubble {
  max-width: 82%;
  padding: 13px 18px;
  border-radius: 20px;
  border: 1px solid var(--cirrus-hairline);
  background: rgba(255, 255, 255, 0.88);
}

.msg-row.is-user .msg-bubble {
  background: var(--cirrus-obsidian);
  border-color: var(--cirrus-obsidian);
  color: #ffffff;
}

.user-text {
  font-size: 13.5px;
  line-height: 1.6;
  white-space: pre-wrap;
}

.msg-meta {
  margin-top: 8px;
  font-size: 11px;
  color: var(--cirrus-ink-muted);
}

.composer-wrap {
  padding: 12px 20px 18px;
}

.chat-input-bar {
  display: flex;
  gap: 10px;
  padding: 8px 10px;
}

.chat-input-bar :deep(.el-input__wrapper) {
  border-radius: 999px !important;
  box-shadow: none !important;
  background-color: transparent !important;
}

.logs-layout {
  display: grid;
  grid-template-columns: 215px 1fr;
  gap: 14px;
  height: calc(100vh - 110px);
}

.logs-list {
  border-right: 1px solid var(--cirrus-hairline);
  padding-right: 10px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.log-item {
  width: 100%;
  text-align: left;
  padding: 10px 12px;
  border-radius: 16px;
  border: 1px solid var(--cirrus-hairline);
  background: rgba(255, 255, 255, 0.75);
  cursor: pointer;
}

.log-item.is-active {
  border-color: var(--cirrus-sky);
  background: var(--cirrus-sky-soft);
}

.log-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.scene-pill {
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 11px;
  background: rgba(255, 255, 255, 0.9);
  border: 1px solid var(--cirrus-hairline);
}

.log-id {
  font-size: 11.5px;
  color: var(--cirrus-ink-muted);
}

.log-meta {
  margin-top: 6px;
  font-size: 11px;
  color: var(--cirrus-ink-muted);
}

.log-preview {
  overflow-y: auto;
  padding-right: 4px;
}
</style>
