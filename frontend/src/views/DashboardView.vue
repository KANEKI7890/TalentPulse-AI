<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import * as echarts from 'echarts'
import { Cpu, Refresh, WarningFilled } from '@element-plus/icons-vue'
import EChartBox from '@/components/EChartBox.vue'
import LiquidGlass from '@/components/LiquidGlass.vue'
import {
  fetchDashboardOverviewApi,
  type DashboardOverviewOut,
} from '@/api/dashboard'

const router = useRouter()
const loading = ref(true)
const overview = ref<DashboardOverviewOut | null>(null)

const CLUSTER_COLORS: Record<string, string> = {
  高潜核心骨干: '#0284c7',
  稳定贡献者: '#15803d',
  成长停滞期: '#ea580c',
  过劳倦怠高危群: '#e11d48',
}

const RISK_COLORS: Record<string, string> = {
  HIGH: '#e11d48',
  MEDIUM: '#f97316',
  LOW: '#22c55e',
  UNSCORED: '#94a3b8',
}
const encodeHTML = echarts.format.encodeHTML

async function loadOverview() {
  loading.value = true
  try {
    overview.value = await fetchDashboardOverviewApi()
  } finally {
    loading.value = false
  }
}

const pcaOption = computed<echarts.EChartsCoreOption>(() => {
  const points = overview.value?.pca_points ?? []
  const grouped = new Map<string, Array<{ value: [number, number]; raw: (typeof points)[number] }>>()
  for (const pt of points) {
    const arr = grouped.get(pt.cluster_label) ?? []
    arr.push({ value: [pt.pca_x, pt.pca_y], raw: pt })
    grouped.set(pt.cluster_label, arr)
  }

  return {
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'item',
      backgroundColor: 'rgba(11, 13, 18, 0.92)',
      borderWidth: 0,
      padding: [10, 14],
      textStyle: { color: '#f8fafc', fontSize: 12 },
      formatter: (params: unknown) => {
        const p = params as { data?: { raw?: (typeof points)[number] } }
        const r = p.data?.raw
        if (!r) return ''
        return [
          `<strong>${encodeHTML(r.name)}</strong> (${encodeHTML(r.emp_no)})`,
          `部门：${encodeHTML(r.dept_name)}`,
          `画像：${encodeHTML(r.cluster_label)}`,
          `风险概率：${(r.risk_probability * 100).toFixed(1)}% (${encodeHTML(r.risk_level)})`,
          `<span style="color:#7dd3fc">点击跳转仿真沙盘</span>`,
        ].join('<br/>')
      },
    },
    legend: {
      top: 0,
      right: 12,
      icon: 'circle',
      itemWidth: 9,
      itemHeight: 9,
      textStyle: { fontSize: 12, color: '#475569' },
    },
    grid: { left: 44, right: 20, top: 52, bottom: 32 },
    xAxis: {
      name: 'PC1',
      nameLocation: 'end',
      splitLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.16)' } },
      axisLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.35)' } },
    },
    yAxis: {
      name: 'PC2',
      nameGap: 12,
      splitLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.16)' } },
      axisLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.35)' } },
    },
    series: Array.from(grouped.entries()).map(([label, data]) => ({
      name: label,
      type: 'scatter',
      symbolSize: 8.5,
      itemStyle: { color: CLUSTER_COLORS[label] || '#64748b', opacity: 0.84 },
      emphasis: { scale: 1.5 },
      data,
    })),
  }
})

const deptRiskOption = computed<echarts.EChartsCoreOption>(() => {
  const depts = overview.value?.dept_risk_stats ?? []
  return {
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
      backgroundColor: 'rgba(11, 13, 18, 0.92)',
      borderWidth: 0,
      textStyle: { color: '#f8fafc', fontSize: 12 },
    },
    legend: {
      top: 0,
      left: 0,
      icon: 'circle',
      itemWidth: 9,
      itemHeight: 9,
      textStyle: { fontSize: 12, color: '#475569' },
    },
    grid: { left: 12, right: 14, top: 40, bottom: 16, containLabel: true },
    xAxis: {
      type: 'category',
      data: depts.map((d) => d.dept_name),
      axisLabel: { fontSize: 11.5, color: '#475569' },
      axisLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.3)' } },
    },
    yAxis: {
      type: 'value',
      splitLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.16)' } },
    },
    series: [
      {
        name: '高风险',
        type: 'bar',
        stack: 'risk',
        barMaxWidth: 30,
        itemStyle: { color: RISK_COLORS.HIGH },
        data: depts.map((d) => ({ value: d.high, deptId: d.dept_id })),
      },
      {
        name: '中风险',
        type: 'bar',
        stack: 'risk',
        barMaxWidth: 30,
        itemStyle: { color: RISK_COLORS.MEDIUM },
        data: depts.map((d) => ({ value: d.medium, deptId: d.dept_id })),
      },
      {
        name: '低风险',
        type: 'bar',
        stack: 'risk',
        barMaxWidth: 30,
        itemStyle: { color: RISK_COLORS.LOW, borderRadius: [6, 6, 0, 0] },
        data: depts.map((d) => ({ value: d.low, deptId: d.dept_id })),
      },
    ],
  }
})

const clusterRadarOption = computed<echarts.EChartsCoreOption>(() => {
  const clusters = overview.value?.cluster_stats ?? []
  return {
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'item',
      backgroundColor: 'rgba(11, 13, 18, 0.92)',
      borderWidth: 0,
      textStyle: { color: '#f8fafc', fontSize: 12 },
    },
    legend: {
      bottom: 0,
      icon: 'circle',
      itemWidth: 8,
      itemHeight: 8,
      textStyle: { fontSize: 11.5, color: '#475569' },
    },
    radar: {
      radius: '57%',
      center: ['50%', '43%'],
      axisName: { color: '#334155', fontSize: 12, fontWeight: 500 },
      axisNameGap: 10,
      indicator: [
        { name: '月均工时', max: 250 },
        { name: '月均加班', max: 70 },
        { name: '绩效评分', max: 100 },
        { name: '满意度(×100)', max: 100 },
        { name: '代码活跃度', max: 100 },
        { name: '未晋升(×10)', max: 70 },
      ],
      splitArea: { areaStyle: { color: ['rgba(240, 249, 255, 0.45)', 'rgba(255, 255, 255, 0.6)'] } },
      axisLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.28)' } },
      splitLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.22)' } },
    },
    series: [
      {
        type: 'radar',
        symbolSize: 4,
        data: clusters.map((c) => ({
          name: `${c.cluster_label} (${c.employee_count}人)`,
          value: [
            Number(c.feature_means.monthly_hours.toFixed(1)),
            Number(c.feature_means.overtime_hours.toFixed(1)),
            Number(c.feature_means.last_eval_score.toFixed(1)),
            Number((c.feature_means.satisfaction_level * 100).toFixed(1)),
            Number(c.feature_means.commit_score.toFixed(1)),
            Number((c.feature_means.years_since_promotion * 10).toFixed(1)),
          ],
          lineStyle: { width: 2.2, color: CLUSTER_COLORS[c.cluster_label] || '#0284c7' },
          itemStyle: { color: CLUSTER_COLORS[c.cluster_label] || '#0284c7' },
          areaStyle: { opacity: 0.08, color: CLUSTER_COLORS[c.cluster_label] || '#0284c7' },
        })),
      },
    ],
  }
})

const otSatOption = computed<echarts.EChartsCoreOption>(() => {
  const points = overview.value?.overtime_satisfaction_points ?? []
  const byLevel: Record<string, Array<{ value: [number, number]; raw: (typeof points)[number] }>> = {
    HIGH: [],
    MEDIUM: [],
    LOW: [],
    UNSCORED: [],
  }
  for (const pt of points) {
    const key = pt.risk_level ?? 'UNSCORED'
    byLevel[key].push({ value: [pt.overtime_hours, pt.satisfaction_level], raw: pt })
  }

  const labels = { HIGH: '高风险', MEDIUM: '中风险', LOW: '低风险', UNSCORED: '未评估' }
  const levels = (['HIGH', 'MEDIUM', 'LOW', 'UNSCORED'] as const)
    .filter((level) => level !== 'UNSCORED' || byLevel[level].length > 0)

  return {
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'item',
      backgroundColor: 'rgba(11, 13, 18, 0.92)',
      borderWidth: 0,
      textStyle: { color: '#f8fafc', fontSize: 12 },
      formatter: (params: unknown) => {
        const p = params as { data?: { raw?: (typeof points)[number] } }
        const r = p.data?.raw
        if (!r) return ''
        return `${encodeHTML(r.name)}<br/>加班：${r.overtime_hours} h<br/>满意度：${r.satisfaction_level.toFixed(3)}`
      },
    },
    legend: {
      top: 0,
      right: 16,
      icon: 'circle',
      itemWidth: 9,
      itemHeight: 9,
      textStyle: { fontSize: 12, color: '#475569' },
    },
    grid: { left: 48, right: 24, top: 54, bottom: 34 },
    xAxis: {
      name: '月均加班 (h)',
      nameLocation: 'middle',
      nameGap: 22,
      splitLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.16)' } },
    },
    yAxis: {
      name: '满意度',
      nameGap: 12,
      axisLabel: { color: '#64748b' },
      min: 0,
      max: 1,
      splitLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.16)' } },
    },
    series: levels.map((lvl, idx) => ({
      name: labels[lvl],
      type: 'scatter',
      symbolSize: 7.5,
      itemStyle: { color: RISK_COLORS[lvl], opacity: 0.8 },
      data: byLevel[lvl] ?? [],
      ...(idx === 0
        ? {
            markLine: {
              silent: true,
              symbol: 'none',
              lineStyle: { type: 'dashed', color: '#94a3b8', width: 1 },
              data: [{ xAxis: 35 }, { yAxis: 0.45 }],
            },
          }
        : {}),
    })),
  }
})

const featureImpOption = computed<echarts.EChartsCoreOption>(() => {
  const list = [...(overview.value?.feature_importances ?? [])].reverse()
  return {
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
      backgroundColor: 'rgba(11, 13, 18, 0.92)',
      borderWidth: 0,
      textStyle: { color: '#f8fafc', fontSize: 12 },
      valueFormatter: (val: unknown) => `${(Number(val) * 100).toFixed(2)}%`,
    },
    grid: { left: 10, right: 32, top: 10, bottom: 16, containLabel: true },
    xAxis: {
      type: 'value',
      axisLabel: {
        formatter: (v: number) => `${(v * 100).toFixed(0)}%`,
        fontSize: 11,
        color: '#64748b',
      },
      splitLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.16)' } },
    },
    yAxis: {
      type: 'category',
      data: list.map((f) => f.label),
      axisLabel: { fontSize: 12, color: '#334155' },
    },
    series: [
      {
        type: 'bar',
        barMaxWidth: 16,
        itemStyle: {
          color: {
            type: 'linear',
            x: 0,
            y: 0,
            x2: 1,
            y2: 0,
            colorStops: [
              { offset: 0, color: '#38bdf8' },
              { offset: 1, color: '#0284c7' },
            ],
          },
          borderRadius: [0, 999, 999, 0],
        },
        data: list.map((f) => Number(f.importance.toFixed(4))),
      },
    ],
  }
})

function handlePcaClick(params: echarts.ECElementEvent) {
  const data = params.data as { raw?: { employee_id?: number } } | undefined
  if (data?.raw?.employee_id) {
    router.push({ path: '/risk-center', query: { empId: String(data.raw.employee_id) } })
  }
}

function handleDeptBarClick(params: echarts.ECElementEvent) {
  const data = params.data as { deptId?: number } | undefined
  if (data?.deptId) {
    router.push({ path: '/employees', query: { deptId: String(data.deptId) } })
  }
}

function handleOtSatClick(params: echarts.ECElementEvent) {
  const data = params.data as { raw?: { employee_id?: number } } | undefined
  if (data?.raw?.employee_id) {
    router.push({ path: '/risk-center', query: { empId: String(data.raw.employee_id) } })
  }
}

onMounted(loadOverview)
</script>

<template>
  <div v-loading="loading" class="dashboard-wrap">
    <div class="horizon-bar">
      <div>
        <h1 class="page-heading">全局人才态势驾驶舱</h1>
        <p class="page-desc">实时洞察研发组织负载、K-Means 人才画像分布与点击下钻策略仿真</p>
      </div>
      <div class="horizon-actions">
        <el-button :icon="Refresh" @click="loadOverview">刷新态势</el-button>
        <el-button :icon="Cpu" @click="router.push('/model-lab')">ML 模型实验室</el-button>
        <el-button type="primary" :icon="WarningFilled" @click="router.push('/risk-center')">
          进入预警仿真
        </el-button>
      </div>
    </div>

    <LiquidGlass
      v-if="overview"
      :radius="26"
      :bevel-depth="15"
      :scale="32"
      :aberration="2"
      :frost="12"
      :tint="0.56"
    >
      <div class="telemetry-strip">
        <div class="metric-cell">
          <div class="metric-top">
            <span class="accent-dot is-sky" />
            <span class="metric-label">研发样本总规模</span>
          </div>
          <span class="metric-val tp-num">{{ overview.kpis.total_employees }}</span>
          <span class="metric-sub tp-num">
            在职 {{ overview.kpis.active_employees }} 人 · 已预测
            {{ overview.kpis.predicted_employees }} 人
          </span>
        </div>

        <div class="metric-cell">
          <div class="metric-top">
            <span class="accent-dot is-rose" />
            <span class="metric-label">高 / 中风险预警</span>
          </div>
          <span class="metric-val tp-num" style="color: #be123c">
            {{ overview.kpis.high_risk_count }}
            <span class="metric-slash">/ {{ overview.kpis.medium_risk_count }}</span>
          </span>
          <span class="metric-sub">建议优先关注高风险群体 1v1 面谈</span>
        </div>

        <div class="metric-cell">
          <div class="metric-top">
            <span class="accent-dot is-citrus" />
            <span class="metric-label">团队平均离职概率</span>
          </div>
          <span class="metric-val tp-num">
            {{
              overview.kpis.average_risk_probability !== null
                ? `${(overview.kpis.average_risk_probability * 100).toFixed(1)}%`
                : '—'
            }}
          </span>
          <span class="metric-sub">激活模型全量评估加权均值</span>
        </div>

        <div class="metric-cell">
          <div class="metric-top">
            <span class="accent-dot is-meadow" />
            <span class="metric-label">当前激活预测模型</span>
          </div>
          <span class="metric-val tp-mono" style="font-size: 20px">
            {{ overview.kpis.active_model?.algorithm_name || '未训练' }}
          </span>
          <span class="metric-sub tp-mono">
            <template v-if="overview.kpis.active_model">
              AUC {{ overview.kpis.active_model.roc_auc.toFixed(4) }} · 轮廓
              {{ overview.kpis.active_model.silhouette_score.toFixed(4) }}
            </template>
            <template v-else>请先在 ML 实验室执行训练</template>
          </span>
        </div>
      </div>
    </LiquidGlass>

    <div v-if="overview && !overview.kpis.active_model" class="cirrus-sheet empty-cta">
      <span>当前尚未训练或激活机器学习模型，完成首次训练后将展示全套聚类与风险可视化图谱。</span>
      <el-button type="primary" size="small" @click="router.push('/model-lab')">
        立即训练模型
      </el-button>
    </div>

    <template v-if="overview && overview.kpis.active_model">
      <div class="bento-row bento-7-5">
        <section class="cirrus-sheet">
          <div class="cirrus-sheet-header">
            <div>
              <h2 class="cirrus-sheet-title">K-Means 人才画像 PCA 二维投影</h2>
              <div class="cirrus-sheet-sub">点击任意员工点位直接进入 What-If 策略仿真</div>
            </div>
          </div>
          <div class="cirrus-sheet-body">
            <EChartBox :option="pcaOption" height="330px" @chart-click="handlePcaClick" />
          </div>
        </section>

        <section class="cirrus-sheet">
          <div class="cirrus-sheet-header">
            <div>
              <h2 class="cirrus-sheet-title">各研发部门离职风险分布</h2>
              <div class="cirrus-sheet-sub">点击柱体下钻筛选该部门员工档案</div>
            </div>
          </div>
          <div class="cirrus-sheet-body">
            <EChartBox :option="deptRiskOption" height="330px" @chart-click="handleDeptBarClick" />
          </div>
        </section>
      </div>

      <div class="bento-row bento-5-7">
        <section class="cirrus-sheet">
          <div class="cirrus-sheet-header">
            <div>
              <h2 class="cirrus-sheet-title">四大人才画像多维雷达</h2>
              <div class="cirrus-sheet-sub">工时、加班、绩效、满意度与代码活跃度均值对照</div>
            </div>
          </div>
          <div class="cirrus-sheet-body">
            <EChartBox :option="clusterRadarOption" height="330px" />
          </div>
        </section>

        <section class="cirrus-sheet">
          <div class="cirrus-sheet-header">
            <div>
              <h2 class="cirrus-sheet-title">加班时长 × 工作满意度风险象限</h2>
              <div class="cirrus-sheet-sub">虚线标注 35h 加班阈值与 0.45 满意度警戒线</div>
            </div>
          </div>
          <div class="cirrus-sheet-body">
            <EChartBox :option="otSatOption" height="330px" @chart-click="handleOtSatClick" />
          </div>
        </section>
      </div>

      <section class="cirrus-sheet">
        <div class="cirrus-sheet-header">
          <div>
            <h2 class="cirrus-sheet-title">全局 12 维特征重要度排序</h2>
            <div class="cirrus-sheet-sub">
              基于当前激活模型（{{ overview.kpis.active_model.algorithm_name }}）提取的离职驱动权重
            </div>
          </div>
        </div>
        <div class="cirrus-sheet-body">
          <EChartBox :option="featureImpOption" height="320px" />
        </div>
      </section>
    </template>
  </div>
</template>

<style scoped>
.dashboard-wrap {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.horizon-bar {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 14px;
  padding: 6px 4px 2px;
}

.page-heading {
  margin: 0;
  font-size: 24px;
  font-weight: 500;
  letter-spacing: -0.025em;
  color: var(--cirrus-obsidian);
}

.page-desc {
  margin: 4px 0 0;
  font-size: 13.5px;
  color: var(--cirrus-ink-secondary);
}

.horizon-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.telemetry-strip {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
}

.metric-cell {
  padding: 20px 24px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  border-right: 1px solid var(--cirrus-hairline);
}

.metric-cell:last-child {
  border-right: none;
}

.metric-top {
  display: flex;
  align-items: center;
  gap: 7px;
}

.accent-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
}
.accent-dot.is-sky {
  background: var(--cirrus-sky);
}
.accent-dot.is-citrus {
  background: var(--cirrus-citrus);
}
.accent-dot.is-meadow {
  background: var(--cirrus-meadow);
}
.accent-dot.is-rose {
  background: var(--cirrus-rose);
}

.metric-label {
  font-size: 12.5px;
  color: var(--cirrus-ink-secondary);
  font-weight: 500;
}

.metric-val {
  font-size: 30px;
  font-weight: 500;
  color: var(--cirrus-obsidian);
  letter-spacing: -0.03em;
  line-height: 1.15;
}

.metric-slash {
  font-size: 18px;
  color: var(--cirrus-citrus);
}

.metric-sub {
  font-size: 12px;
  color: var(--cirrus-ink-muted);
}

.empty-cta {
  padding: 20px 24px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  font-size: 13.5px;
}

.bento-row {
  display: grid;
  gap: 18px;
}

.bento-7-5 {
  grid-template-columns: 7fr 5fr;
}

.bento-5-7 {
  grid-template-columns: 5fr 7fr;
}

@media (max-width: 1120px) {
  .telemetry-strip {
    grid-template-columns: repeat(2, 1fr);
  }
  .metric-cell:nth-child(2) {
    border-right: none;
  }
  .metric-cell:nth-child(1),
  .metric-cell:nth-child(2) {
    border-bottom: 1px solid var(--cirrus-hairline);
  }
  .bento-7-5,
  .bento-5-7 {
    grid-template-columns: 1fr;
  }
}
</style>
