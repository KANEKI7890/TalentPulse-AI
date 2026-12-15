<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import type * as echarts from 'echarts'
import { ElMessage } from 'element-plus'
import { ChatDotRound, Refresh, Search } from '@element-plus/icons-vue'
import EChartBox from '@/components/EChartBox.vue'
import LiquidGlass from '@/components/LiquidGlass.vue'
import {
  getEmployeeDetailApi,
  listEmployeesApi,
  type EmployeeAdminOut,
  type RiskLevel,
} from '@/api/employees'
import {
  predictEmployeeApi,
  simulateWhatIfApi,
  type PredictionDetailOut,
  type WhatIfResponse,
} from '@/api/ml'

const route = useRoute()
const router = useRouter()

const rosterLoading = ref(false)
const detailLoading = ref(false)
const simLoading = ref(false)

const filterRisk = ref<RiskLevel | 'ALL'>('HIGH')
const keyword = ref('')
const roster = ref<EmployeeAdminOut[]>([])
const selectedEmployee = ref<EmployeeAdminOut | null>(null)
const prediction = ref<PredictionDetailOut | null>(null)
const simResult = ref<WhatIfResponse | null>(null)

const whatIf = reactive({
  salary_delta_pct: 0,
  overtime_delta_hours: 0,
  project_delta: 0,
  promotion_reset: false,
  satisfaction_boost: 0,
})

let simTimer: number | null = null
let rosterRequest = 0
let detailRequest = 0
let simulationRequest = 0

function clearSimulationTimer() {
  if (simTimer !== null) {
    window.clearTimeout(simTimer)
    simTimer = null
  }
}

async function loadRoster() {
  const request = ++rosterRequest
  rosterLoading.value = true
  try {
    const res = await listEmployeesApi({
      risk_level: filterRisk.value === 'ALL' ? undefined : filterRisk.value,
      keyword: keyword.value.trim() || undefined,
      page: 1,
      page_size: 100,
    })
    if (request === rosterRequest) roster.value = res.items
  } catch {
    // The shared request handler displays the error.
  } finally {
    if (request === rosterRequest) rosterLoading.value = false
  }
}

async function selectEmployeeById(empId: number) {
  const request = ++detailRequest
  simulationRequest++
  clearSimulationTimer()
  detailLoading.value = true
  simLoading.value = false
  selectedEmployee.value = null
  prediction.value = null
  simResult.value = null
  try {
    const emp = await getEmployeeDetailApi(empId)
    if (request !== detailRequest) return
    selectedEmployee.value = emp
    const pred = await predictEmployeeApi(empId)
    if (request !== detailRequest) return
    prediction.value = pred
    await runSimulation()
  } catch {
    // Keep the profile visible when no model is ready or prediction fails.
  } finally {
    if (request === detailRequest) detailLoading.value = false
  }
}

async function runSimulation() {
  const employeeId = selectedEmployee.value?.id
  if (employeeId === undefined || !prediction.value) return
  clearSimulationTimer()
  const request = ++simulationRequest
  simLoading.value = true
  try {
    const result = await simulateWhatIfApi({
      employee_id: employeeId,
      salary_delta_pct: whatIf.salary_delta_pct,
      overtime_delta_hours: whatIf.overtime_delta_hours,
      project_delta: whatIf.project_delta,
      promotion_reset: whatIf.promotion_reset,
      satisfaction_boost: whatIf.satisfaction_boost,
    })
    if (request === simulationRequest) simResult.value = result
  } catch {
    if (request === simulationRequest) simResult.value = null
  } finally {
    if (request === simulationRequest) simLoading.value = false
  }
}

function scheduleSimulation() {
  simulationRequest++
  clearSimulationTimer()
  simResult.value = null
  if (!prediction.value) return
  simLoading.value = true
  simTimer = window.setTimeout(() => {
    void runSimulation()
  }, 180)
}

function applyPreset(preset: 'rest' | 'raise' | 'full' | 'reset') {
  if (preset === 'rest') {
    whatIf.salary_delta_pct = 0
    whatIf.overtime_delta_hours = -25
    whatIf.project_delta = -1
    whatIf.promotion_reset = false
    whatIf.satisfaction_boost = 0.12
  } else if (preset === 'raise') {
    whatIf.salary_delta_pct = 15
    whatIf.overtime_delta_hours = 0
    whatIf.project_delta = 0
    whatIf.promotion_reset = true
    whatIf.satisfaction_boost = 0.1
  } else if (preset === 'full') {
    whatIf.salary_delta_pct = 15
    whatIf.overtime_delta_hours = -25
    whatIf.project_delta = -1
    whatIf.promotion_reset = true
    whatIf.satisfaction_boost = 0.18
  } else {
    whatIf.salary_delta_pct = 0
    whatIf.overtime_delta_hours = 0
    whatIf.project_delta = 0
    whatIf.promotion_reset = false
    whatIf.satisfaction_boost = 0
  }
}

function goAiWithScenario() {
  if (!selectedEmployee.value) {
    ElMessage.warning('请先选择一位员工')
    return
  }
  router.push({
    path: '/ai-advisor',
    query: {
      tab: 'retention',
      empId: String(selectedEmployee.value.id),
      salaryDelta: String(whatIf.salary_delta_pct),
      overtimeDelta: String(whatIf.overtime_delta_hours),
      projectDelta: String(whatIf.project_delta),
      promotionReset: whatIf.promotion_reset ? '1' : '0',
      satisfactionBoost: String(whatIf.satisfaction_boost),
    },
  })
}

function riskClass(level?: RiskLevel | null): string {
  if (level === 'HIGH') return 'is-high'
  if (level === 'MEDIUM') return 'is-medium'
  if (level === 'LOW') return 'is-low'
  return 'is-none'
}

const simChartOption = computed<echarts.EChartsCoreOption>(() => {
  const res = simResult.value
  const before = res ? Number((res.original_probability * 100).toFixed(1)) : 0
  const after = res ? Number((res.adjusted_probability * 100).toFixed(1)) : 0
  const colorMap: Record<RiskLevel, string> = {
    HIGH: '#e11d48',
    MEDIUM: '#f97316',
    LOW: '#22c55e',
  }
  return {
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'axis',
      backgroundColor: 'rgba(11, 13, 18, 0.92)',
      borderWidth: 0,
      textStyle: { color: '#f8fafc', fontSize: 12 },
      valueFormatter: (v: unknown) => `${v}%`,
    },
    grid: { left: 16, right: 20, top: 28, bottom: 20, containLabel: true },
    xAxis: {
      type: 'category',
      data: ['原始离职风险', '干预后风险'],
      axisLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.3)' } },
      axisLabel: { color: '#334155', fontSize: 12 },
    },
    yAxis: {
      type: 'value',
      min: 0,
      max: 100,
      axisLabel: { formatter: '{value}%', color: '#64748b' },
      splitLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.16)' } },
    },
    series: [
      {
        type: 'bar',
        barMaxWidth: 54,
        label: { show: true, position: 'top', formatter: '{c}%', fontWeight: 600, color: '#0b0d12' },
        data: [
          {
            value: before,
            itemStyle: {
              color: res ? colorMap[res.original_risk_level] : '#94a3b8',
              borderRadius: [14, 14, 4, 4],
            },
          },
          {
            value: after,
            itemStyle: {
              color: res ? colorMap[res.adjusted_risk_level] : '#94a3b8',
              borderRadius: [14, 14, 4, 4],
            },
          },
        ],
      },
    ],
  }
})

const factorsOption = computed<echarts.EChartsCoreOption>(() => {
  const factors = [...(prediction.value?.top_factors ?? [])].reverse()
  return {
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
      backgroundColor: 'rgba(11, 13, 18, 0.92)',
      borderWidth: 0,
      textStyle: { color: '#f8fafc', fontSize: 12 },
      valueFormatter: (v: unknown) => `${(Number(v) * 100).toFixed(1)}%`,
    },
    grid: { left: 10, right: 28, top: 10, bottom: 16, containLabel: true },
    xAxis: {
      type: 'value',
      axisLabel: { formatter: (v: number) => `${(v * 100).toFixed(0)}%`, color: '#64748b' },
      splitLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.16)' } },
    },
    yAxis: {
      type: 'category',
      data: factors.map((f) => f.label),
      axisLabel: { fontSize: 12, color: '#334155' },
    },
    series: [
      {
        type: 'bar',
        barMaxWidth: 18,
        itemStyle: {
          color: {
            type: 'linear',
            x: 0,
            y: 0,
            x2: 1,
            y2: 0,
            colorStops: [
              { offset: 0, color: '#fb923c' },
              { offset: 1, color: '#e11d48' },
            ],
          },
          borderRadius: [0, 999, 999, 0],
        },
        data: factors.map((f) => Number(f.impact.toFixed(4))),
      },
    ],
  }
})

watch(
  () => ({ ...whatIf }),
  () => {
    if (selectedEmployee.value) {
      scheduleSimulation()
    }
  },
  { deep: true },
)

onMounted(async () => {
  await loadRoster()
  const qEmpId = Number(route.query.empId)
  if (Number.isInteger(qEmpId) && qEmpId > 0) {
    await selectEmployeeById(qEmpId)
  } else if (roster.value.length > 0) {
    await selectEmployeeById(roster.value[0].id)
  } else {
    filterRisk.value = 'ALL'
    await loadRoster()
    if (roster.value.length > 0) {
      await selectEmployeeById(roster.value[0].id)
    }
  }
})

onBeforeUnmount(() => {
  rosterRequest++
  detailRequest++
  simulationRequest++
  clearSimulationTimer()
})
</script>

<template>
  <div class="risk-workbench">
    <aside class="roster-rail cirrus-sheet">
      <div class="rail-top">
        <el-segmented
          v-model="filterRisk"
          :options="[
            { label: '高风险', value: 'HIGH' },
            { label: '中风险', value: 'MEDIUM' },
            { label: '全部', value: 'ALL' },
          ]"
          block
          size="small"
          @change="loadRoster"
        />
        <el-input
          v-model="keyword"
          placeholder="搜索姓名或工号..."
          size="small"
          clearable
          :prefix-icon="Search"
          style="margin-top: 10px"
          @keyup.enter="loadRoster"
          @clear="loadRoster"
        />
      </div>

      <div v-loading="rosterLoading" class="rail-list">
        <button
          v-for="item in roster"
          :key="item.id"
          type="button"
          class="roster-item"
          :class="{ 'is-selected': selectedEmployee?.id === item.id }"
          @click="selectEmployeeById(item.id)"
        >
          <div class="roster-row-top">
            <span class="roster-name">{{ item.name }}</span>
            <span class="tp-risk-pill" :class="riskClass(item.latest_prediction?.risk_level)">
              {{
                item.latest_prediction
                  ? `${(item.latest_prediction.risk_probability * 100).toFixed(1)}%`
                  : '未预测'
              }}
            </span>
          </div>
          <div class="roster-row-sub">
            <span class="tp-mono">{{ item.emp_no }}</span>
            <span>{{ item.dept_name }}</span>
          </div>
        </button>

        <el-empty v-if="!rosterLoading && roster.length === 0" description="暂无匹配人员" :image-size="60" />
      </div>
    </aside>

    <main v-loading="detailLoading" class="studio-main">
      <template v-if="selectedEmployee">
        <section class="cirrus-sheet">
          <div class="cirrus-sheet-header">
            <div>
              <div class="emp-headline">
                <h1 class="emp-big-name">{{ selectedEmployee.name }}</h1>
                <span class="tp-mono emp-code">{{ selectedEmployee.emp_no }}</span>
                <span class="level-chip tp-mono">{{ selectedEmployee.job_level }}</span>
                <span v-if="prediction" class="cluster-chip">{{ prediction.cluster_label }}</span>
              </div>
              <div class="cirrus-sheet-sub">
                {{ selectedEmployee.dept_name }} · {{ selectedEmployee.job_title }} · 司龄
                {{ selectedEmployee.tenure_years }} 年
              </div>
            </div>
            <div style="display: flex; gap: 8px; flex-wrap: wrap">
              <el-button size="small" :icon="Refresh" @click="selectEmployeeById(selectedEmployee.id)">
                重算归因
              </el-button>
              <el-button type="primary" size="small" :icon="ChatDotRound" @click="goAiWithScenario">
                携带参数生成 DeepSeek 方案
              </el-button>
            </div>
          </div>

          <div class="facts-grid tp-num">
            <div class="fact-cell">
              <span class="fact-k">月均加班 / 总工时</span>
              <span class="fact-v">
                {{ selectedEmployee.overtime_hours }}h / {{ selectedEmployee.monthly_hours }}h
              </span>
            </div>
            <div class="fact-cell">
              <span class="fact-k">满意度指数</span>
              <span class="fact-v">{{ selectedEmployee.satisfaction_level.toFixed(3) }}</span>
            </div>
            <div class="fact-cell">
              <span class="fact-k">月薪 / 未晋升</span>
              <span class="fact-v">
                {{ selectedEmployee.monthly_salary }}k / {{ selectedEmployee.years_since_promotion }}年
              </span>
            </div>
            <div class="fact-cell">
              <span class="fact-k">并行项目 / 未休年假</span>
              <span class="fact-v">
                {{ selectedEmployee.project_count }}个 / {{ selectedEmployee.unused_leave_days }}天
              </span>
            </div>
          </div>
        </section>

        <div v-if="!prediction" class="cirrus-sheet" style="padding: 20px 24px">
          <span>尚未训练或激活机器学习模型，无法执行实时归因与 What-If 仿真。</span>
          <el-button
            type="primary"
            size="small"
            style="margin-left: 12px"
            @click="router.push('/model-lab')"
          >
            前往 ML 实验室
          </el-button>
        </div>

        <template v-else>
          <LiquidGlass
            :radius="28"
            :bevel-depth="16"
            :scale="32"
            :aberration="2"
            :frost="14"
            :tint="0.55"
          >
            <div class="whatif-console">
              <div class="console-header">
                <div>
                  <h2 class="cirrus-sheet-title">What-If 留人策略仿真沙盘</h2>
                  <div class="cirrus-sheet-sub">
                    拖动滑块或选择策略胶囊，实时调用 ML 模型推演干预前后概率变化
                  </div>
                </div>
                <div class="preset-row">
                  <el-button size="small" @click="applyPreset('rest')">减负调休</el-button>
                  <el-button size="small" @click="applyPreset('raise')">加薪晋升</el-button>
                  <el-button size="small" type="primary" @click="applyPreset('full')">
                    综合强留
                  </el-button>
                  <el-button size="small" text @click="applyPreset('reset')">重置</el-button>
                </div>
              </div>

              <div class="console-body">
                <div class="sliders-box">
                  <div class="slider-item">
                    <div class="slider-head">
                      <span>调薪幅度</span>
                      <strong class="tp-mono">
                        {{ whatIf.salary_delta_pct >= 0 ? '+' : '' }}{{ whatIf.salary_delta_pct }}%
                      </strong>
                    </div>
                    <el-slider v-model="whatIf.salary_delta_pct" :min="-10" :max="30" :step="1" />
                  </div>

                  <div class="slider-item">
                    <div class="slider-head">
                      <span>月均加班时长调整</span>
                      <strong class="tp-mono">
                        {{ whatIf.overtime_delta_hours >= 0 ? '+' : ''
                        }}{{ whatIf.overtime_delta_hours }} h
                      </strong>
                    </div>
                    <el-slider v-model="whatIf.overtime_delta_hours" :min="-40" :max="10" :step="1" />
                  </div>

                  <div class="slider-item">
                    <div class="slider-head">
                      <span>并行项目数调整</span>
                      <strong class="tp-mono">
                        {{ whatIf.project_delta >= 0 ? '+' : '' }}{{ whatIf.project_delta }} 个
                      </strong>
                    </div>
                    <el-slider v-model="whatIf.project_delta" :min="-3" :max="2" :step="1" />
                  </div>

                  <div class="slider-item">
                    <div class="slider-head">
                      <span>预期管理沟通满意度提升</span>
                      <strong class="tp-mono">+{{ whatIf.satisfaction_boost.toFixed(2) }}</strong>
                    </div>
                    <el-slider v-model="whatIf.satisfaction_boost" :min="0" :max="0.25" :step="0.01" />
                  </div>

                  <div class="switch-row">
                    <span>给予晋升 / 职级突破（清零未晋升年数）</span>
                    <el-switch v-model="whatIf.promotion_reset" />
                  </div>
                </div>

                <div v-loading="simLoading" class="sim-output">
                  <div v-if="simResult" class="delta-banner tp-num">
                    <div>
                      <div class="delta-label">预计离职概率降幅</div>
                      <div
                        class="delta-number"
                        :style="{
                          color:
                            simResult.risk_reduction > 0
                              ? 'var(--cirrus-meadow)'
                              : simResult.risk_reduction < 0
                                ? 'var(--cirrus-rose)'
                                : 'var(--cirrus-obsidian)',
                        }"
                      >
                        {{ simResult.risk_reduction >= 0 ? '-' : '+'
                        }}{{ Math.abs(simResult.risk_reduction * 100).toFixed(1) }}%
                      </div>
                    </div>
                    <div class="level-shift">
                      <span class="tp-risk-pill" :class="riskClass(simResult.original_risk_level)">
                        {{ simResult.original_risk_level }}
                      </span>
                      <span class="arrow">→</span>
                      <span class="tp-risk-pill" :class="riskClass(simResult.adjusted_risk_level)">
                        {{ simResult.adjusted_risk_level }}
                      </span>
                    </div>
                  </div>
                  <EChartBox :option="simChartOption" height="235px" />
                </div>
              </div>
            </div>
          </LiquidGlass>

          <section class="cirrus-sheet">
            <div class="cirrus-sheet-header">
              <div>
                <h2 class="cirrus-sheet-title">单人 Top-5 风险驱动因子归因</h2>
                <div class="cirrus-sheet-sub">结合个人偏离训练中位数方向与模型全局特征权重计算</div>
              </div>
            </div>
            <div class="cirrus-sheet-body attribution-grid">
              <EChartBox :option="factorsOption" height="230px" />
              <div class="factor-list">
                <div v-for="(f, idx) in prediction.top_factors" :key="f.feature" class="factor-row">
                  <div class="factor-top">
                    <span class="factor-title">
                      <span class="tp-mono" style="color: var(--cirrus-citrus)">#{{ idx + 1 }}</span>
                      {{ f.label }}
                    </span>
                    <span class="tp-mono factor-impact">
                      贡献占比 {{ (f.impact * 100).toFixed(1) }}%
                    </span>
                  </div>
                  <div class="factor-desc">{{ f.description }}</div>
                </div>
                <el-empty
                  v-if="prediction.top_factors.length === 0"
                  description="该员工各项指标均处于健康基线范围内"
                  :image-size="48"
                />
              </div>
            </div>
          </section>
        </template>
      </template>

      <div v-else-if="!detailLoading" class="cirrus-sheet" style="padding: 40px">
        <el-empty description="请在左侧选择一位员工查看风险归因与仿真" />
      </div>
    </main>
  </div>
</template>

<style scoped>
.risk-workbench {
  display: grid;
  grid-template-columns: 300px 1fr;
  gap: 18px;
  align-items: start;
}

.roster-rail {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 118px);
  position: sticky;
  top: 86px;
  overflow: hidden;
}

.rail-top {
  padding: 16px;
  border-bottom: 1px solid var(--cirrus-hairline);
}

.rail-list {
  flex: 1;
  overflow-y: auto;
  padding: 10px;
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.roster-item {
  width: 100%;
  text-align: left;
  border: 1px solid transparent;
  background: transparent;
  border-radius: 16px;
  padding: 10px 13px;
  cursor: pointer;
  transition: background-color 150ms ease, border-color 150ms ease, transform 140ms ease;
}

.roster-item:hover {
  background: rgba(255, 255, 255, 0.72);
}

.roster-item.is-selected {
  background: #ffffff;
  border-color: var(--cirrus-sky-border);
  box-shadow: 0 6px 16px -8px rgba(2, 132, 199, 0.25);
}

.roster-row-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.roster-name {
  font-size: 13.5px;
  font-weight: 500;
  color: var(--cirrus-obsidian);
}

.roster-row-sub {
  display: flex;
  justify-content: space-between;
  margin-top: 5px;
  font-size: 11.5px;
  color: var(--cirrus-ink-muted);
}

.studio-main {
  display: flex;
  flex-direction: column;
  gap: 18px;
  min-width: 0;
}

.emp-headline {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}

.emp-big-name {
  margin: 0;
  font-size: 20px;
  font-weight: 500;
  letter-spacing: -0.02em;
  color: var(--cirrus-obsidian);
}

.emp-code {
  font-size: 12.5px;
  color: var(--cirrus-sky);
}

.level-chip,
.cluster-chip {
  padding: 2px 10px;
  border-radius: 999px;
  font-size: 12px;
  background: var(--cirrus-sky-soft);
  color: #0369a1;
}

.facts-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
}

.fact-cell {
  padding: 14px 22px;
  border-right: 1px solid var(--cirrus-hairline);
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.fact-cell:last-child {
  border-right: none;
}

.fact-k {
  font-size: 12px;
  color: var(--cirrus-ink-muted);
}

.fact-v {
  font-size: 15px;
  font-weight: 500;
  color: var(--cirrus-obsidian);
}

.whatif-console {
  padding: 20px 24px 22px;
}

.console-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--cirrus-hairline);
}

.preset-row {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.console-body {
  display: grid;
  grid-template-columns: 1.1fr 0.9fr;
  gap: 24px;
  padding-top: 18px;
  align-items: center;
}

.sliders-box {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.slider-head {
  display: flex;
  justify-content: space-between;
  font-size: 13px;
  color: var(--cirrus-ink);
  margin-bottom: 2px;
}

.switch-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-top: 12px;
  border-top: 1px solid var(--cirrus-hairline);
  font-size: 13px;
}

.sim-output {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.delta-banner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px;
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.72);
  border: 1px solid rgba(255, 255, 255, 0.92);
}

.delta-label {
  font-size: 12px;
  color: var(--cirrus-ink-muted);
}

.delta-number {
  font-size: 26px;
  font-weight: 500;
  letter-spacing: -0.025em;
  line-height: 1.2;
}

.level-shift {
  display: flex;
  align-items: center;
  gap: 8px;
}

.arrow {
  color: var(--cirrus-ink-muted);
}

.attribution-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
  align-items: center;
}

.factor-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.factor-row {
  padding: 11px 14px;
  border-radius: 16px;
  background: rgba(248, 250, 252, 0.72);
  border: 1px solid var(--cirrus-hairline);
}

.factor-top {
  display: flex;
  justify-content: space-between;
  font-size: 13px;
  margin-bottom: 4px;
}

.factor-title {
  font-weight: 500;
}

.factor-impact {
  color: var(--cirrus-rose);
  font-size: 12px;
}

.factor-desc {
  font-size: 12.5px;
  color: var(--cirrus-ink-secondary);
}

@media (max-width: 1120px) {
  .risk-workbench {
    grid-template-columns: 1fr;
  }
  .roster-rail {
    position: static;
    height: 320px;
  }
  .console-body,
  .attribution-grid,
  .facts-grid {
    grid-template-columns: 1fr;
  }
}
</style>
