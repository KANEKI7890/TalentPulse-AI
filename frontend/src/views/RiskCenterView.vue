<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import type * as echarts from 'echarts'
import { ElMessage } from 'element-plus'
import { ChatDotRound, Refresh, Search } from '@element-plus/icons-vue'
import EChartBox from '@/components/EChartBox.vue'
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

async function loadRoster() {
  rosterLoading.value = true
  try {
    const res = await listEmployeesApi({
      risk_level: filterRisk.value === 'ALL' ? undefined : filterRisk.value,
      keyword: keyword.value.trim() || undefined,
      page: 1,
      page_size: 100,
    })
    roster.value = res.items
  } finally {
    rosterLoading.value = false
  }
}

async function selectEmployeeById(empId: number) {
  detailLoading.value = true
  try {
    const [emp, pred] = await Promise.all([
      getEmployeeDetailApi(empId),
      predictEmployeeApi(empId),
    ])
    selectedEmployee.value = emp
    prediction.value = pred
    await runSimulation()
  } catch {
    prediction.value = null
  } finally {
    detailLoading.value = false
  }
}

async function runSimulation() {
  if (!selectedEmployee.value) return
  simLoading.value = true
  try {
    simResult.value = await simulateWhatIfApi({
      employee_id: selectedEmployee.value.id,
      salary_delta_pct: whatIf.salary_delta_pct,
      overtime_delta_hours: whatIf.overtime_delta_hours,
      project_delta: whatIf.project_delta,
      promotion_reset: whatIf.promotion_reset,
      satisfaction_boost: whatIf.satisfaction_boost,
    })
  } catch {
    simResult.value = null
  } finally {
    simLoading.value = false
  }
}

function scheduleSimulation() {
  if (simTimer !== null) {
    window.clearTimeout(simTimer)
  }
  simTimer = window.setTimeout(() => {
    runSimulation()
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
  runSimulation()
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
    HIGH: '#dc2626',
    MEDIUM: '#d97706',
    LOW: '#059669',
  }
  return {
    tooltip: { trigger: 'axis', valueFormatter: (v: unknown) => `${v}%` },
    grid: { left: 16, right: 24, top: 24, bottom: 20, containLabel: true },
    xAxis: {
      type: 'category',
      data: ['当前原始风险', '策略干预后风险'],
      axisLine: { lineStyle: { color: '#d4d1c7' } },
    },
    yAxis: {
      type: 'value',
      min: 0,
      max: 100,
      axisLabel: { formatter: '{value}%' },
      splitLine: { lineStyle: { color: '#f0eee8' } },
    },
    series: [
      {
        type: 'bar',
        barMaxWidth: 52,
        label: { show: true, position: 'top', formatter: '{c}%', fontWeight: 700 },
        data: [
          {
            value: before,
            itemStyle: {
              color: res ? colorMap[res.original_risk_level] : '#94a3b8',
              borderRadius: [6, 6, 0, 0],
            },
          },
          {
            value: after,
            itemStyle: {
              color: res ? colorMap[res.adjusted_risk_level] : '#94a3b8',
              borderRadius: [6, 6, 0, 0],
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
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
      valueFormatter: (v: unknown) => `${(Number(v) * 100).toFixed(1)}%`,
    },
    grid: { left: 10, right: 28, top: 10, bottom: 16, containLabel: true },
    xAxis: {
      type: 'value',
      axisLabel: { formatter: (v: number) => `${(v * 100).toFixed(0)}%` },
      splitLine: { lineStyle: { color: '#f0eee8' } },
    },
    yAxis: {
      type: 'category',
      data: factors.map((f) => f.label),
      axisLabel: { fontSize: 12 },
    },
    series: [
      {
        type: 'bar',
        barMaxWidth: 18,
        itemStyle: { color: '#dc2626', borderRadius: [0, 4, 4, 0] },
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
  if (simTimer !== null) {
    window.clearTimeout(simTimer)
  }
})
</script>

<template>
  <div class="risk-workbench">
    <aside class="roster-rail tp-panel">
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
        <section class="tp-panel">
          <div class="tp-panel-header">
            <div>
              <div class="emp-headline">
                <span class="emp-big-name">{{ selectedEmployee.name }}</span>
                <span class="tp-mono emp-code">{{ selectedEmployee.emp_no }}</span>
                <el-tag size="small" effect="plain">{{ selectedEmployee.job_level }}</el-tag>
                <span v-if="prediction" class="cluster-chip">{{ prediction.cluster_label }}</span>
              </div>
              <div class="tp-panel-sub">
                {{ selectedEmployee.dept_name }} · {{ selectedEmployee.job_title }} · 司龄
                {{ selectedEmployee.tenure_years }} 年
              </div>
            </div>
            <div style="display: flex; gap: 8px">
              <el-button size="small" :icon="Refresh" @click="selectEmployeeById(selectedEmployee.id)">
                重算归因
              </el-button>
              <el-button type="primary" size="small" :icon="ChatDotRound" @click="goAiWithScenario">
                带仿真参数生成 DeepSeek 方案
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

        <el-alert
          v-if="!prediction"
          type="warning"
          :closable="false"
          show-icon
          title="尚未训练或激活机器学习模型，无法执行实时归因与 What-If 仿真"
        >
          <el-button type="primary" size="small" @click="router.push('/model-lab')">
            前往 ML 模型实验室训练
          </el-button>
        </el-alert>

        <template v-else>
          <div class="studio-grid">
            <section class="tp-panel">
              <div class="tp-panel-header">
                <div>
                  <h2 class="tp-panel-title">What-If 留人策略仿真沙盘</h2>
                  <div class="tp-panel-sub">拖动滑块或点击预设策略，实时调用模型推演风险变化</div>
                </div>
                <div class="preset-row">
                  <el-button size="small" plain @click="applyPreset('rest')">减负调休</el-button>
                  <el-button size="small" plain @click="applyPreset('raise')">加薪晋升</el-button>
                  <el-button size="small" plain type="primary" @click="applyPreset('full')">
                    综合强留
                  </el-button>
                  <el-button size="small" text @click="applyPreset('reset')">重置</el-button>
                </div>
              </div>

              <div class="tp-panel-body sliders-box">
                <div class="slider-item">
                  <div class="slider-head">
                    <span>调薪幅度</span>
                    <strong class="tp-mono">{{ whatIf.salary_delta_pct >= 0 ? '+' : '' }}{{ whatIf.salary_delta_pct }}%</strong>
                  </div>
                  <el-slider v-model="whatIf.salary_delta_pct" :min="-10" :max="30" :step="1" />
                </div>

                <div class="slider-item">
                  <div class="slider-head">
                    <span>月均加班时长调整</span>
                    <strong class="tp-mono">{{ whatIf.overtime_delta_hours >= 0 ? '+' : '' }}{{ whatIf.overtime_delta_hours }} h</strong>
                  </div>
                  <el-slider v-model="whatIf.overtime_delta_hours" :min="-40" :max="10" :step="1" />
                </div>

                <div class="slider-item">
                  <div class="slider-head">
                    <span>并行项目数调整</span>
                    <strong class="tp-mono">{{ whatIf.project_delta >= 0 ? '+' : '' }}{{ whatIf.project_delta }} 个</strong>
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
            </section>

            <section class="tp-panel">
              <div class="tp-panel-header">
                <div>
                  <h2 class="tp-panel-title">干预前后风险对比</h2>
                  <div class="tp-panel-sub">基于当前激活模型反事实概率重算</div>
                </div>
              </div>
              <div v-loading="simLoading" class="tp-panel-body">
                <div v-if="simResult" class="delta-banner tp-num">
                  <div>
                    <div class="delta-label">预计离职概率降幅</div>
                    <div
                      class="delta-number"
                      :style="{
                        color:
                          simResult.risk_reduction > 0
                            ? 'var(--tp-risk-low)'
                            : simResult.risk_reduction < 0
                              ? 'var(--tp-risk-high)'
                              : 'var(--tp-text-main)',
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
                <EChartBox :option="simChartOption" height="230px" />
              </div>
            </section>
          </div>

          <section class="tp-panel">
            <div class="tp-panel-header">
              <div>
                <h2 class="tp-panel-title">单人 Top-5 风险驱动因子归因</h2>
                <div class="tp-panel-sub">结合个人偏离训练中位数方向与模型全局特征权重计算</div>
              </div>
            </div>
            <div class="tp-panel-body attribution-grid">
              <EChartBox :option="factorsOption" height="230px" />
              <div class="factor-list">
                <div v-for="(f, idx) in prediction.top_factors" :key="f.feature" class="factor-row">
                  <div class="factor-top">
                    <span class="factor-title">
                      <span class="tp-mono">#{{ idx + 1 }}</span> {{ f.label }}
                    </span>
                    <span class="tp-mono factor-impact">贡献占比 {{ (f.impact * 100).toFixed(1) }}%</span>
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

      <el-empty v-else-if="!detailLoading" description="请在左侧选择一位员工查看风险归因与仿真" />
    </main>
  </div>
</template>

<style scoped>
.risk-workbench {
  display: grid;
  grid-template-columns: 310px 1fr;
  gap: 16px;
  align-items: start;
}

.roster-rail {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 108px);
  position: sticky;
  top: 0;
  overflow: hidden;
}

.rail-top {
  padding: 14px;
  border-bottom: 1px solid var(--tp-border);
}

.rail-list {
  flex: 1;
  overflow-y: auto;
  padding: 8px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.roster-item {
  width: 100%;
  text-align: left;
  border: 1px solid transparent;
  background: transparent;
  border-radius: 8px;
  padding: 10px 11px;
  cursor: pointer;
  transition: background-color 140ms ease, border-color 140ms ease;
}

.roster-item:hover {
  background: var(--tp-bg);
}

.roster-item.is-selected {
  background: var(--tp-primary-soft);
  border-color: #bfdbfe;
}

.roster-row-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.roster-name {
  font-size: 13.5px;
  font-weight: 600;
  color: var(--tp-text-main);
}

.roster-row-sub {
  display: flex;
  justify-content: space-between;
  margin-top: 5px;
  font-size: 11.5px;
  color: var(--tp-text-muted);
}

.studio-main {
  display: flex;
  flex-direction: column;
  gap: 16px;
  min-width: 0;
}

.emp-headline {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}

.emp-big-name {
  font-size: 18px;
  font-weight: 700;
}

.emp-code {
  font-size: 12.5px;
  color: var(--tp-text-muted);
}

.cluster-chip {
  padding: 2px 9px;
  border-radius: 999px;
  font-size: 12px;
  background: var(--tp-surface-muted);
  color: var(--tp-text-main);
}

.facts-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
}

.fact-cell {
  padding: 13px 20px;
  border-right: 1px solid var(--tp-border);
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.fact-cell:last-child {
  border-right: none;
}

.fact-k {
  font-size: 12px;
  color: var(--tp-text-muted);
}

.fact-v {
  font-size: 14.5px;
  font-weight: 600;
  color: var(--tp-text-main);
}

.studio-grid {
  display: grid;
  grid-template-columns: 1.15fr 0.85fr;
  gap: 16px;
}

.preset-row {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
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
  margin-bottom: 2px;
}

.switch-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-top: 10px;
  border-top: 1px solid var(--tp-border);
  font-size: 13px;
}

.delta-banner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 14px;
  border-radius: 8px;
  background: var(--tp-bg);
  border: 1px solid var(--tp-border);
  margin-bottom: 10px;
}

.delta-label {
  font-size: 12px;
  color: var(--tp-text-muted);
}

.delta-number {
  font-size: 24px;
  font-weight: 700;
  line-height: 1.2;
}

.level-shift {
  display: flex;
  align-items: center;
  gap: 8px;
}

.arrow {
  color: var(--tp-text-muted);
  font-weight: 600;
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
  padding: 10px 12px;
  border: 1px solid var(--tp-border);
  border-radius: 8px;
  background: var(--tp-bg);
}

.factor-top {
  display: flex;
  justify-content: space-between;
  font-size: 13px;
  margin-bottom: 4px;
}

.factor-title {
  font-weight: 600;
}

.factor-impact {
  color: var(--tp-risk-high);
  font-size: 12px;
}

.factor-desc {
  font-size: 12.5px;
  color: var(--tp-text-secondary);
}

@media (max-width: 1120px) {
  .risk-workbench {
    grid-template-columns: 1fr;
  }
  .roster-rail {
    position: static;
    height: 320px;
  }
  .studio-grid,
  .attribution-grid,
  .facts-grid {
    grid-template-columns: 1fr;
  }
}
</style>
