<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import type * as echarts from 'echarts'
import { ChatDotRound, Refresh } from '@element-plus/icons-vue'
import EChartBox from '@/components/EChartBox.vue'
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

  return {
    tooltip: {
      trigger: 'item',
      formatter: (params: unknown) => {
        const p = params as { seriesIndex?: number; name?: string }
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
    legend: { bottom: 0, icon: 'circle', itemWidth: 9, itemHeight: 9 },
    radar: {
      radius: '64%',
      center: ['50%', '46%'],
      indicator: metrics.map((m) => ({ name: m.label, max: 100 })),
      splitArea: { areaStyle: { color: ['#faf9f6', '#ffffff'] } },
      axisLine: { lineStyle: { color: '#e6e4dd' } },
      splitLine: { lineStyle: { color: '#e6e4dd' } },
    },
    series: [
      {
        type: 'radar',
        data: [
          {
            name: '个人指标',
            value: metrics.map((m) => normalize(m.personal_value, m.max_value)),
            lineStyle: { width: 2.2, color: '#1d4ed8' },
            itemStyle: { color: '#1d4ed8' },
            areaStyle: { color: 'rgba(29, 78, 216, 0.14)' },
          },
          {
            name: '部门在职均值',
            value: metrics.map((m) =>
              m.department_average !== null ? normalize(m.department_average, m.max_value) : 0,
            ),
            lineStyle: { width: 2, type: 'dashed', color: '#0d9488' },
            itemStyle: { color: '#0d9488' },
            areaStyle: { color: 'rgba(13, 148, 136, 0.08)' },
          },
        ],
      },
    ],
  }
})

onMounted(loadPersonal)
</script>

<template>
  <div v-loading="loading" class="portal-wrap">
    <div v-if="data" class="portal-header tp-panel">
      <div class="identity-block">
        <div class="emp-title">
          <span class="emp-name">{{ data.employee.name }}</span>
          <span class="emp-code tp-mono">{{ data.employee.emp_no }}</span>
          <el-tag size="small" effect="plain">{{ data.employee.job_level }}</el-tag>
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

    <div v-if="data" class="privacy-note">
      已启用 RBAC 隐私边界：个人工作台仅展示本人工作效能指标与所在部门脱敏均值对照，不包含任何组织管理预测或离职评估标签。
    </div>

    <div v-if="data" class="portal-grid">
      <section class="tp-panel">
        <div class="tp-panel-header">
          <div>
            <h2 class="tp-panel-title">个人效能与部门基线七维雷达</h2>
            <div class="tp-panel-sub">已按各维度参考上限归一化为 0–100 刻度（悬停查看原始数值）</div>
          </div>
        </div>
        <div class="tp-panel-body">
          <EChartBox :option="radarOption" height="360px" />
        </div>
      </section>

      <section class="tp-panel">
        <div class="tp-panel-header">
          <div>
            <h2 class="tp-panel-title">维度明细对照</h2>
            <div class="tp-panel-sub">部门在职样本不足 3 人时自动隐藏均值以保护同事隐私</div>
          </div>
        </div>
        <div class="tp-panel-body" style="padding: 0">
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
                <span v-else style="color: var(--tp-text-muted)">—</span>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </section>
    </div>

    <el-empty
      v-else-if="!loading"
      description="当前账号未绑定员工档案，请用绑定了工号的员工账号查看个人工作台"
    />
  </div>
</template>

<style scoped>
.portal-wrap {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.portal-header {
  padding: 18px 22px;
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
  font-size: 20px;
  font-weight: 700;
  letter-spacing: -0.02em;
}

.emp-code {
  font-size: 12.5px;
  color: var(--tp-text-muted);
}

.emp-meta {
  font-size: 13px;
  color: var(--tp-text-secondary);
  margin-top: 4px;
}

.status-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}

.status-pill {
  padding: 5px 12px;
  border-radius: 999px;
  font-size: 12.5px;
  font-weight: 500;
  background: var(--tp-primary-soft);
  color: var(--tp-primary);
  border: 1px solid #bfdbfe;
}

.privacy-note {
  padding: 10px 14px;
  border-radius: 8px;
  background: var(--tp-risk-low-bg);
  border: 1px solid var(--tp-risk-low-border);
  color: #065f46;
  font-size: 12.5px;
}

.portal-grid {
  display: grid;
  grid-template-columns: 1.1fr 0.9fr;
  gap: 16px;
}

.unit {
  font-size: 11.5px;
  color: var(--tp-text-muted);
  margin-left: 3px;
}

@media (max-width: 960px) {
  .portal-grid {
    grid-template-columns: 1fr;
  }
}
</style>
