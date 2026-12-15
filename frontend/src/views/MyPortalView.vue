<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import type * as echarts from 'echarts'
import { ChatDotRound, Refresh } from '@element-plus/icons-vue'
import EChartBox from '@/components/EChartBox.vue'
import LiquidGlass from '@/components/LiquidGlass.vue'
import { fetchPersonalDashboardApi, type DashboardPersonalOut } from '@/api/dashboard'

const router = useRouter()
const loading = ref(true)
const data = ref<DashboardPersonalOut | null>(null)

async function loadPersonal() {
  loading.value = true
  try {
    data.value = await fetchPersonalDashboardApi()
  } finally {
    loading.value = false
  }
}

const radarOption = computed<echarts.EChartsCoreOption>(() => {
  const metrics = data.value?.radar_metrics ?? []
  if (!metrics.length) return {}

  const normalize = (val: number, max: number) =>
    max > 0 ? Number(((val / max) * 100).toFixed(1)) : 0
  const hasDepartmentAverage = metrics.some((metric) => metric.department_average !== null)

  return {
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'item',
      backgroundColor: 'rgba(11, 13, 18, 0.92)',
      borderWidth: 0,
      textStyle: { color: '#f8fafc', fontSize: 12 },
      formatter: (params: unknown) => {
        const p = params as { name?: string }
        const isPersonal = p.name === '个人指标'
        return [
          `<strong>${p.name || ''}</strong>`,
          ...metrics.map((m) => {
            const raw = isPersonal ? m.personal_value : m.department_average
            const display = raw !== null ? `${raw} ${m.unit}` : '部门样本不足已隐藏'
            return `${m.label}：${display}`
          }),
        ].join('<br/>')
      },
    },
    legend: {
      bottom: 0,
      icon: 'circle',
      itemWidth: 9,
      itemHeight: 9,
      textStyle: { color: '#475569' },
    },
    radar: {
      radius: '60%',
      center: ['50%', '44%'],
      axisName: { color: '#334155', fontSize: 12, fontWeight: 500 },
      axisNameGap: 10,
      indicator: metrics.map((m) => ({ name: m.label, max: 100 })),
      splitArea: { areaStyle: { color: ['rgba(240, 249, 255, 0.45)', 'rgba(255, 255, 255, 0.6)'] } },
      axisLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.28)' } },
      splitLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.22)' } },
    },
    series: [
      {
        type: 'radar',
        data: [
          {
            name: '个人指标',
            value: metrics.map((m) => normalize(m.personal_value, m.max_value)),
            lineStyle: { width: 2.4, color: '#0284c7' },
            itemStyle: { color: '#0284c7' },
            areaStyle: { color: 'rgba(2, 132, 199, 0.16)' },
          },
          ...(hasDepartmentAverage ? [{
            name: '部门在职均值',
            value: metrics.map((m) =>
              m.department_average !== null ? normalize(m.department_average, m.max_value) : '-',
            ),
            lineStyle: { width: 2, type: 'dashed', color: '#15803d' },
            itemStyle: { color: '#15803d' },
            areaStyle: { color: 'rgba(21, 128, 61, 0.08)' },
          }] : []),
        ],
      },
    ],
  }
})

onMounted(loadPersonal)
</script>

<template>
  <div v-loading="loading" class="portal-wrap">
    <LiquidGlass
      v-if="data"
      :radius="28"
      :bevel-depth="15"
      :scale="32"
      :aberration="2"
      :frost="12"
      :tint="0.56"
    >
      <div class="portal-hero">
        <div>
          <div class="emp-title">
            <h1 class="emp-name">{{ data.employee.name }}</h1>
            <span class="emp-code tp-mono">{{ data.employee.emp_no }}</span>
            <span class="level-pill tp-mono">{{ data.employee.job_level }}</span>
          </div>
          <div class="emp-meta">
            {{ data.dept_name }} · {{ data.employee.job_title }}
          </div>
        </div>

        <div class="status-actions">
          <span class="status-pill">{{ data.status_hint }}</span>
          <el-button size="small" :icon="Refresh" @click="loadPersonal">刷新</el-button>
          <el-button
            size="small"
            type="primary"
            :icon="ChatDotRound"
            @click="router.push('/ai-advisor')"
          >
            获取 AI 成长建议
          </el-button>
        </div>
      </div>
    </LiquidGlass>

    <div v-if="data" class="privacy-pill">
      <span class="privacy-dot" />
      <span>
        RBAC 隐私保护已激活：个人工作台仅展示本人工作效能指标与部门脱敏基线，不展示任何管理预测或离职评估标签。
      </span>
    </div>

    <div v-if="data" class="portal-grid">
      <section class="cirrus-sheet">
        <div class="cirrus-sheet-header">
          <div>
            <h2 class="cirrus-sheet-title">个人效能与部门基线七维雷达</h2>
            <div class="cirrus-sheet-sub">各维度已按参考上限归一化为 0–100 刻度（悬停查看原始数值）</div>
          </div>
        </div>
        <div class="cirrus-sheet-body">
          <EChartBox :option="radarOption" height="360px" />
        </div>
      </section>

      <section class="cirrus-sheet" style="overflow: hidden">
        <div class="cirrus-sheet-header">
          <div>
            <h2 class="cirrus-sheet-title">维度明细对照</h2>
            <div class="cirrus-sheet-sub">部门在职样本不足 3 人时自动隐藏均值以保护隐私</div>
          </div>
        </div>
        <el-table :data="data.radar_metrics" style="width: 100%">
          <el-table-column prop="label" label="效能维度" />
          <el-table-column label="个人当前值" align="right">
            <template #default="{ row }">
              <strong class="tp-num">{{ row.personal_value }}</strong>
              <span class="unit">{{ row.unit }}</span>
            </template>
          </el-table-column>
          <el-table-column label="部门均值" align="right">
            <template #default="{ row }">
              <template v-if="row.department_average !== null">
                <span class="tp-num">{{ row.department_average }}</span>
                <span class="unit">{{ row.unit }}</span>
              </template>
              <span v-else style="color: var(--cirrus-ink-muted)">—</span>
            </template>
          </el-table-column>
        </el-table>
      </section>
    </div>

    <div v-else-if="!loading" class="cirrus-sheet" style="padding: 36px">
      <el-empty description="当前账号未绑定员工档案，请使用绑定了工号的员工账号查看个人工作台" />
    </div>
  </div>
</template>

<style scoped>
.portal-wrap {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.portal-hero {
  padding: 22px 26px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 16px;
}

.emp-title {
  display: flex;
  align-items: center;
  gap: 10px;
}

.emp-name {
  margin: 0;
  font-size: 24px;
  font-weight: 500;
  letter-spacing: -0.025em;
  color: var(--cirrus-obsidian);
}

.emp-code {
  font-size: 13px;
  color: var(--cirrus-sky);
}

.level-pill {
  padding: 2px 10px;
  border-radius: 999px;
  font-size: 11.5px;
  background: rgba(255, 255, 255, 0.85);
  border: 1px solid var(--cirrus-hairline);
}

.emp-meta {
  font-size: 13.5px;
  color: var(--cirrus-ink-secondary);
  margin-top: 4px;
}

.status-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}

.status-pill {
  padding: 6px 14px;
  border-radius: 999px;
  font-size: 12.5px;
  font-weight: 500;
  background: var(--cirrus-sky-soft);
  color: #0369a1;
  border: 1px solid var(--cirrus-sky-border);
}

.privacy-pill {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  padding: 10px 16px;
  border-radius: 999px;
  background: rgba(220, 252, 231, 0.72);
  border: 1px solid var(--cirrus-meadow-border);
  color: #166534;
  font-size: 12.5px;
  align-self: flex-start;
}

.privacy-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--cirrus-meadow);
  flex-shrink: 0;
}

.portal-grid {
  display: grid;
  grid-template-columns: 1.1fr 0.9fr;
  gap: 18px;
}

.unit {
  font-size: 11.5px;
  color: var(--cirrus-ink-muted);
  margin-left: 3px;
}

@media (max-width: 960px) {
  .portal-grid {
    grid-template-columns: 1fr;
  }
}
</style>
