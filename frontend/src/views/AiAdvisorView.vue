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
import {
  getEmployeeDetailApi,
  listEmployeesApi,
  type EmployeeAdminOut,
} from '@/api/employees'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const authStore = useAuthStore()

// Admin vs Employee mode
const modeTab = ref<'retention' | 'growth' | 'chat'>(
  authStore.isAdmin ? 'retention' : 'growth',
)

// Employees list for Admin selection
const employeeOptions = ref<EmployeeAdminOut[]>([])
const selectedEmpId = ref<number | undefined>(undefined)
const attachedWhatIf = ref<AiRetentionWhatIf | null>(null)
const notes = ref('')

// Streaming document generation state (retention / growth)
const docMarkdown = ref('')
const docStreaming = ref(false)
const docMeta = ref<AiStreamDoneEvent | null>(null)
let docController: AbortController | null = null

// Chat state
const chatEmpId = ref<number | undefined>(undefined)
const chatInput = ref('')
const chatStreaming = ref(false)
const chatMessages = ref<Array<AiChatMessage & { meta?: AiStreamDoneEvent }>>([])
let chatController: AbortController | null = null

// History drawer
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
  docController = new AbortController()

  const callbacks = {
    onChunk: (text: string) => {
      docMarkdown.value += text
    },
    onDone: (meta: AiStreamDoneEvent) => {
      docMeta.value = meta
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
        docController.signal,
      )
    } else {
      await streamGrowthAdviceApi(callbacks, docController.signal)
    }
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '生成失败')
  } finally {
    docStreaming.value = false
    docController = null
  }
}

function stopDocStream() {
  docController?.abort()
  docStreaming.value = false
}

async function copyMarkdown() {
  if (!docMarkdown.value.trim()) return
  await navigator.clipboard.writeText(docMarkdown.value)
  ElMessage.success('已复制 Markdown 正文到剪贴板')
}

async function sendChat(presetText?: string) {
  const question = (presetText ?? chatInput.value).trim()
  if (!question || chatStreaming.value) return

  const historyPayload = chatMessages.value.map((m) => ({
    role: m.role,
    content: m.content,
  }))
  chatMessages.value.push({ role: 'user', content: question })
  if (!presetText) chatInput.value = ''

  chatMessages.value.push({ role: 'assistant', content: '' })
  const assistantIndex = chatMessages.value.length - 1
  chatStreaming.value = true
  chatController = new AbortController()

  try {
    await streamAiChatApi(
      {
        question,
        history: historyPayload,
        employee_id: authStore.isAdmin ? (chatEmpId.value ?? null) : null,
      },
      {
        onChunk: (text) => {
          chatMessages.value[assistantIndex].content += text
        },
        onDone: (meta) => {
          chatMessages.value[assistantIndex].meta = meta
        },
      },
      chatController.signal,
    )
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '对话请求失败')
    if (!chatMessages.value[assistantIndex].content) {
      chatMessages.value[assistantIndex].content = '请求未完成，请重试。'
    }
  } finally {
    chatStreaming.value = false
    chatController = null
  }
}

function stopChatStream() {
  chatController?.abort()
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
  docController?.abort()
  chatController?.abort()
})
</script>

<template>
  <div class="advisor-wrap">
    <section class="tp-panel advisor-header">
      <div class="header-left">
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
      </div>
      <el-button size="small" :icon="Clock" @click="openLogsDrawer">历史诊断记录</el-button>
    </section>

    <section v-if="modeTab === 'retention' || modeTab === 'growth'" class="tp-panel doc-studio">
      <div class="tp-panel-header doc-controls">
        <template v-if="authStore.isAdmin">
          <div class="admin-controls">
            <el-select
              v-model="selectedEmpId"
              filterable
              placeholder="选择要面谈的员工"
              style="width: 260px"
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
              placeholder="可选：补充主管面谈背景备注（如近期项目压力、调岗意向）"
              clearable
              style="flex: 1; min-width: 240px"
            />
          </div>
        </template>
        <template v-else>
          <div>
            <h2 class="tp-panel-title">个人效能与工作平衡建议生成</h2>
            <div class="tp-panel-sub">基于个人近期工作强度与部门基线生成结构化成长指引</div>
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
          <el-button
            v-else
            type="primary"
            :icon="Promotion"
            @click="generateDocument"
          >
            {{ authStore.isAdmin ? '生成留任面谈方案' : '生成个人成长建议' }}
          </el-button>
          <el-button
            v-if="docMarkdown"
            plain
            :icon="CopyDocument"
            @click="copyMarkdown"
          >
            复制
          </el-button>
        </div>
      </div>

      <div v-if="authStore.isAdmin && whatIfSummary" class="whatif-strip">
        <span>已附加 What-If 策略仿真参数：<strong class="tp-mono">{{ whatIfSummary }}</strong></span>
        <el-button link type="primary" size="small" @click="attachedWhatIf = null">清除仿真参数</el-button>
      </div>

      <div class="tp-panel-body doc-canvas">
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

    <section v-else class="tp-panel chat-studio">
      <div class="tp-panel-header">
        <div class="chat-head-left">
          <h2 class="tp-panel-title">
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

      <div class="chat-input-bar">
        <el-input
          v-model="chatInput"
          placeholder="输入问题，按 Enter 发送..."
          :disabled="chatStreaming"
          @keyup.enter="sendChat()"
        />
        <el-button v-if="chatStreaming" type="danger" plain :icon="VideoPause" @click="stopChatStream">
          停止
        </el-button>
        <el-button v-else type="primary" :icon="Promotion" @click="sendChat()">发送</el-button>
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
              <el-tag size="small" effect="plain">{{ sceneLabel(item.scene_type) }}</el-tag>
              <span class="tp-mono log-id">#{{ item.id }}</span>
            </div>
            <div class="log-meta tp-mono">
              {{ item.is_fallback ? '本地兜底' : item.model_name }} · {{ item.latency_ms }}ms
            </div>
          </button>
          <el-empty v-if="!logsLoading && logs.length === 0" description="暂无历史记录" :image-size="56" />
        </div>
        <div class="log-preview">
          <MarkdownView
            v-if="activeLogPreview"
            :content="activeLogPreview.response_markdown"
          />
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

.advisor-header {
  padding: 14px 20px;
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
  padding: 9px 20px;
  background: var(--tp-primary-soft);
  border-bottom: 1px solid #bfdbfe;
  font-size: 12.5px;
  color: #1e40af;
}

.doc-canvas {
  min-height: 380px;
}

.doc-footer {
  padding: 10px 20px;
  border-top: 1px solid var(--tp-border);
  background: #faf9f6;
  display: flex;
  flex-wrap: wrap;
  gap: 18px;
  font-size: 12px;
  color: var(--tp-text-muted);
}

.chat-studio {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 180px);
  min-height: 460px;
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
  padding: 20px;
}

.chat-empty {
  max-width: 680px;
  margin: 24px auto;
}

.chat-empty-title {
  font-size: 13.5px;
  color: var(--tp-text-secondary);
  margin-bottom: 12px;
}

.prompt-chips {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.prompt-chip {
  text-align: left;
  padding: 11px 14px;
  border-radius: 8px;
  border: 1px solid var(--tp-border);
  background: var(--tp-bg);
  color: var(--tp-text-main);
  font-size: 13px;
  cursor: pointer;
  transition: border-color 140ms ease, background-color 140ms ease;
}

.prompt-chip:hover {
  border-color: var(--tp-primary);
  background: var(--tp-primary-soft);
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
  padding: 12px 16px;
  border-radius: 10px;
  border: 1px solid var(--tp-border);
  background: var(--tp-surface);
}

.msg-row.is-user .msg-bubble {
  background: var(--tp-primary);
  border-color: var(--tp-primary);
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
  color: var(--tp-text-muted);
}

.chat-input-bar {
  display: flex;
  gap: 10px;
  padding: 14px 20px;
  border-top: 1px solid var(--tp-border);
  background: #faf9f6;
}

.logs-layout {
  display: grid;
  grid-template-columns: 210px 1fr;
  gap: 14px;
  height: calc(100vh - 110px);
}

.logs-list {
  border-right: 1px solid var(--tp-border);
  padding-right: 10px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.log-item {
  width: 100%;
  text-align: left;
  padding: 9px 10px;
  border-radius: 8px;
  border: 1px solid var(--tp-border);
  background: var(--tp-surface);
  cursor: pointer;
}

.log-item.is-active {
  border-color: var(--tp-primary);
  background: var(--tp-primary-soft);
}

.log-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.log-id {
  font-size: 11.5px;
  color: var(--tp-text-muted);
}

.log-meta {
  margin-top: 6px;
  font-size: 11px;
  color: var(--tp-text-muted);
}

.log-preview {
  overflow-y: auto;
  padding-right: 4px;
}
</style>
