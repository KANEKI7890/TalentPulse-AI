<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import type * as echarts from 'echarts'
import { Cpu, Refresh, WarningFilled } from '@element-plus/icons-vue'
import EChartBox from '@/components/EChartBox.vue'
import {
  fetchDashboardOverviewApi,
  type DashboardOverviewOut,
} from '@/api/dashboard'

const router = useRouter()
const loading = ref(true)
const overview = ref<DashboardOverviewOut | null>(null)

const CLUSTER_COLORS: Record<string, string> = {
  高潜核心骨干: '#1d4ed8',
  稳定贡献者: '#0d9488',
  成长停滞期: '#d97706',
  过劳倦怠高危群: '#dc2626',
}

const RISK_COLORS: Record<string, string> = {
  HIGH: '#dc2626',
  MEDIUM: '#d97706',
  LOW: '#059669',
}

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
    tooltip: {
      trigger: 'item',
      backgroundColor: '#141518',
      borderWidth: 0,
      textStyle: { color: '#f8fafc', fontSize: 12 },
      formatter: (params: unknown) => {
        const p = params as { data?: { raw?: (typeof points)[number] } }
        const r = p.data?.raw
        if (!r) return ''
        return [
          `<strong>${r.name}</strong> (${r.emp_no})`,
          `部门：${r.dept_name}`,
          `画像：${r.cluster_label}`,
          `风险概率：${(r.risk_probability * 100).toFixed(1)}% (${r.risk_level})`,
          `<span style="color:#93c5fd">点击跳转仿真分析</span>`,
        ].join('<br/>')
      },
    },
    legend: { top: 0, left: 0, icon: 'circle', itemWidth: 9, itemHeight: 9, textStyle: { fontSize: 12 } },
    grid: { left: 44, right: 20, top: 40, bottom: 32 },
    xAxis: {
      name: 'PC1',
      nameLocation: 'end',
      splitLine: { lineStyle: { color: '#f0eee8' } },
      axisLine: { lineStyle: { color: '#d4d1c7' } },
    },
    yAxis: {
      name: 'PC2',
      splitLine: { lineStyle: { color: '#f0eee8' } },
      axisLine: { lineStyle: { color: '#d4d1c7' } },
    },
    series: Array.from(grouped.entries()).map(([label, data]) => ({
      name: label,
      type: 'scatter',
      symbolSize: 8,
      itemStyle: { color: CLUSTER_COLORS[label] || '#64748b', opacity: 0.82 },
      emphasis: { scale: 1.45 },
      data,
    })),
  }
})

const deptRiskOption = computed<echarts.EChartsCoreOption>(() => {
  const depts = overview.value?.dept_risk_stats ?? []
  return {
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    legend: { top: 0, left: 0, itemWidth: 10, itemHeight: 10, textStyle: { fontSize: 12 } },
    grid: { left: 14, right: 16, top: 38, bottom: 20, containLabel: true },
    xAxis: {
      type: 'category',
      data: depts.map((d) => d.dept_name),
      axisLabel: { fontSize: 11.5, color: '#52525b' },
      axisLine: { lineStyle: { color: '#d4d1c7' } },
    },
    yAxis: {
      type: 'value',
      splitLine: { lineStyle: { color: '#f0eee8' } },
    },
    series: [
      {
        name: '高风险',
        type: 'bar',
        stack: 'risk',
        barMaxWidth: 32,
        itemStyle: { color: RISK_COLORS.HIGH },
        data: depts.map((d) => ({ value: d.high, deptId: d.dept_id })),
      },
      {
        name: '中风险',
        type: 'bar',
        stack: 'risk',
        barMaxWidth: 32,
        itemStyle: { color: RISK_COLORS.MEDIUM },
        data: depts.map((d) => ({ value: d.medium, deptId: d.dept_id })),
      },
      {
        name: '低风险',
        type: 'bar',
        stack: 'risk',
        barMaxWidth: 32,
        itemStyle: { color: RISK_COLORS.LOW },
        data: depts.map((d) => ({ value: d.low, deptId: d.dept_id })),
      },
    ],
  }
})

const clusterRadarOption = computed<echarts.EChartsCoreOption>(() => {
  const clusters = overview.value?.cluster_stats ?? []
  return {
    tooltip: { trigger: 'item' },
    legend: {
      bottom: 0,
      icon: 'circle',
      itemWidth: 8,
      itemHeight: 8,
      textStyle: { fontSize: 11.5 },
    },
    radar: {
      radius: '62%',
      center: ['50%', '46%'],
      indicator: [
        { name: '月均工时', max: 250 },
        { name: '月均加班', max: 70 },
        { name: '绩效评分', max: 100 },
        { name: '满意度(×100)', max: 100 },
        { name: '代码活跃度', max: 100 },
        { name: '未晋升(×10)', max: 70 },
      ],
      splitArea: { areaStyle: { color: ['#faf9f6', '#ffffff'] } },
      axisLine: { lineStyle: { color: '#e6e4dd' } },
      splitLine: { lineStyle: { color: '#e6e4dd' } },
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
          lineStyle: { width: 2, color: CLUSTER_COLORS[c.cluster_label] || '#1d4ed8' },
          itemStyle: { color: CLUSTER_COLORS[c.cluster_label] || '#1d4ed8' },
          areaStyle: { opacity: 0.08, color: CLUSTER_COLORS[c.cluster_label] || '#1d4ed8' },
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
  }
  for (const pt of points) {
    const key = pt.risk_level ?? 'LOW'
    if (!byLevel[key]) byLevel[key] = []
    byLevel[key].push({ value: [pt.overtime_hours, pt.satisfaction_level], raw: pt })
  }

  const labels: Record<string, string> = { HIGH: '高风险', MEDIUM: '中风险', LOW: '低风险' }

  return {
    tooltip: {
      trigger: 'item',
      formatter: (params: unknown) => {
        const p = params as { data?: { raw?: (typeof points)[number] } }
        const r = p.data?.raw
        if (!r) return ''
        return `${r.name}<br/>加班：${r.overtime_hours} h<br/>满意度：${r.satisfaction_level.toFixed(3)}`
      },
    },
    legend: { top: 0, left: 0, icon: 'circle', itemWidth: 9, itemHeight: 9, textStyle: { fontSize: 12 } },
    grid: { left: 48, right: 24, top: 38, bottom: 34 },
    xAxis: {
      name: '月均加班 (h)',
      nameLocation: 'middle',
      nameGap: 22,
      splitLine: { lineStyle: { color: '#f0eee8' } },
    },
    yAxis: {
      name: '满意度',
      min: 0,
      max: 1,
      splitLine: { lineStyle: { color: '#f0eee8' } },
    },
    series: (['HIGH', 'MEDIUM', 'LOW'] as const).map((lvl, idx) => ({
      name: labels[lvl],
      type: 'scatter',
      symbolSize: 7,
      itemStyle: { color: RISK_COLORS[lvl], opacity: 0.78 },
      data: byLevel[lvl] ?? [],
      ...(idx === 0
        ? {
            markLine: {
              silent: true,
              symbol: 'none',
              lineStyle: { type: 'dashed', color: '#9ca3af', width: 1 },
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
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
      valueFormatter: (val: unknown) => `${(Number(val) * 100).toFixed(2)}%`,
    },
    grid: { left: 10, right: 32, top: 10, bottom: 16, containLabel: true },
    xAxis: {
      type: 'value',
      axisLabel: {
        formatter: (v: number) => `${(v * 100).toFixed(0)}%`,
        fontSize: 11,
      },
      splitLine: { lineStyle: { color: '#f0eee8' } },
    },
    yAxis: {
      type: 'category',
      data: list.map((f) => f.label),
      axisLabel: { fontSize: 12, color: '#3f3f46' },
    },
    series: [
      {
        type: 'bar',
        barMaxWidth: 16,
        itemStyle: { color: '#1d4ed8', borderRadius: [0, 4, 4, 0] },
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
    <div class="toolbar-row">
      <div class="toolbar-note">
        全员离职风险与研发工作负载实时态势总览（支持点击图表点位直接下钻）
      </div>
      <div class="toolbar-actions">
        <el-button size="small" :icon="Refresh" @click="loadOverview">刷新态势</el-button>
        <el-button size="small" :icon="Cpu" @click="router.push('/model-lab')">
          ML 模型实验室
        </el-button>
        <el-button
          size="small"
          type="primary"
          :icon="WarningFilled"
          @click="router.push('/risk-center')"
        >
          进入预警仿真
        </el-button>
      </div>
    </div>

    <div v-if="overview" class="telemetry-strip tp-panel">
      <div class="metric-cell">
        <span class="metric-label">研发样本库总规模</span>
        <span class="metric-val tp-num">{{ overview.kpis.total_employees }}</span>
        <span class="metric-sub tp-num">
          在职档案 {{ overview.kpis.active_employees }} 人 · 已评估
          {{ overview.kpis.predicted_employees }} 人
        </span>
      </div>
      <div class="metric-cell">
        <span class="metric-label">高 / 中风险预警人数</span>
        <span class="metric-val tp-num" style="color: var(--tp-risk-high)">
          {{ overview.kpis.high_risk_count }}
          <span class="metric-slash">/ {{ overview.kpis.medium_risk_count }}</span>
        </span>
        <span class="metric-sub">建议优先关注高风险群体 1v1 沟通</span>
      </div>
      <div class="metric-cell">
        <span class="metric-label">团队平均离职概率</span>
        <span class="metric-val tp-num">
          {{
            overview.kpis.average_risk_probability !== null
              ? `${(overview.kpis.average_risk_probability * 100).toFixed(1)}%`
              : '—'
          }}
        </span>
        <span class="metric-sub">由当前激活模型全量预测加权计算</span>
      </div>
      <div class="metric-cell">
        <span class="metric-label">当前激活预测模型</span>
        <span class="metric-val tp-mono" style="font-size: 19px">
          {{ overview.kpis.active_model?.algorithm_name || '未训练' }}
        </span>
        <span class="metric-sub tp-mono">
          <template v-if="overview.kpis.active_model">
            AUC {{ overview.kpis.active_model.roc_auc.toFixed(4) }} · 轮廓
            {{ overview.kpis.active_model.silhouette_score.toFixed(4) }}
          </template>
          <template v-else>请前往 ML 模型实验室完成首次训练</template>
        </span>
      </div>
    </div>

    <el-alert
      v-if="overview && !overview.kpis.active_model"
      type="warning"
      show-icon
      :closable="false"
      title="当前尚无激活的机器学习模型，散点与风险分布将在训练完成后自动生成"
      style="margin-top: 16px"
    >
      <template #default>
        <el-button type="primary" size="small" @click="router.push('/model-lab')">
          立即前往训练模型
        </el-button>
      </template>
    </el-alert>

    <template v-if="overview && overview.kpis.active_model">
      <div class="bento-row bento-7-5">
        <section class="tp-panel">
          <div class="tp-panel-header">
            <div>
              <h2 class="tp-panel-title">K-Means 人才画像 PCA 二维分布</h2>
              <div class="tp-panel-sub">基于 6 维工作状态特征降维投影 · 点击任意点位进入仿真</div>
            </div>
          </div>
          <div class="tp-panel-body">
            <EChartBox :option="pcaOption" height="330px" @chart-click="handlePcaClick" />
          </div>
        </section>

        <section class="tp-panel">
          <div class="tp-panel-header">
            <div>
              <h2 class="tp-panel-title">各研发部门离职风险分布</h2>
              <div class="tp-panel-sub">点击部门柱体跳转至该部门人员档案</div>
            </div>
          </div>
          <div class="tp-panel-body">
            <EChartBox :option="deptRiskOption" height="330px" @chart-click="handleDeptBarClick" />
          </div>
        </section>
      </div>

      <div class="bento-row bento-5-7">
        <section class="tp-panel">
          <div class="tp-panel-header">
            <div>
              <h2 class="tp-panel-title">四大人才画像多维特征雷达</h2>
              <div class="tp-panel-sub">工时、加班、绩效、满意度与活跃度群体均值对照</div>
            </div>
          </div>
          <div class="tp-panel-body">
            <EChartBox :option="clusterRadarOption" height="330px" />
          </div>
        </section>

        <section class="tp-panel">
          <div class="tp-panel-header">
            <div>
              <h2 class="tp-panel-title">加班时长 × 工作满意度风险象限</h2>
              <div class="tp-panel-sub">虚线标识 35h 加班阈值与 0.45 满意度警戒线</div>
            </div>
          </div>
          <div class="tp-panel-body">
            <EChartBox :option="otSatOption" height="330px" @chart-click="handleOtSatClick" />
          </div>
        </section>
      </div>

      <section class="tp-panel" style="margin-top: 16px">
        <div class="tp-panel-header">
          <div>
            <h2 class="tp-panel-title">全局 12 维特征重要度排序</h2>
            <div class="tp-panel-sub">
              基于当前激活模型（{{ overview.kpis.active_model.algorithm_name }}）提取的离职驱动权重
            </div>
          </div>
        </div>
        <div class="tp-panel-body">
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
  gap: 16px;
}

.toolbar-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;
}

.toolbar-note {
  font-size: 13px;
  color: var(--tp-text-secondary);
}

.toolbar-actions {
  display: flex;
  gap: 8px;
}

.telemetry-strip {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
}

.metric-cell {
  padding: 18px 20px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  border-right: 1px solid var(--tp-border);
}

.metric-cell:last-child {
  border-right: none;
}

.metric-label {
  font-size: 12.5px;
  color: var(--tp-text-muted);
  font-weight: 500;
}

.metric-val {
  font-size: 26px;
  font-weight: 700;
  color: var(--tp-text-main);
  letter-spacing: -0.02em;
  line-height: 1.2;
}

.metric-slash {
  font-size: 17px;
  font-weight: 600;
  color: var(--tp-risk-medium);
}

.metric-sub {
  font-size: 12px;
  color: var(--tp-text-muted);
}

.bento-row {
  display: grid;
  gap: 16px;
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
    border-bottom: 1px solid var(--tp-border);
  }
  .bento-7-5,
  .bento-5-7 {
    grid-template-columns: 1fr;
  }
}
</style>
