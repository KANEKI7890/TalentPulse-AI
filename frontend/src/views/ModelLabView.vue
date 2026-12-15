<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import type * as echarts from 'echarts'
import { ElMessage } from 'element-plus'
import { Check, Cpu, Refresh } from '@element-plus/icons-vue'
import EChartBox from '@/components/EChartBox.vue'
import { fetchDashboardOverviewApi, type DashboardClusterStats } from '@/api/dashboard'
import {
  activateModelRunApi,
  listModelRunsApi,
  trainModelsApi,
  type MlModelRunOut,
} from '@/api/ml'

const loading = ref(true)
const training = ref(false)
const activatingId = ref<number | null>(null)
const runs = ref<MlModelRunOut[]>([])
const selectedRun = ref<MlModelRunOut | null>(null)
const clusterStats = ref<DashboardClusterStats[]>([])

async function loadData() {
  loading.value = true
  try {
    const [runList, overview] = await Promise.all([
      listModelRunsApi(),
      fetchDashboardOverviewApi(),
    ])
    runs.value = runList
    clusterStats.value = overview.cluster_stats
    const active = runList.find((r) => r.is_active) ?? runList[0] ?? null
    if (!selectedRun.value || !runList.some((r) => r.id === selectedRun.value?.id)) {
      selectedRun.value = active
    } else {
      selectedRun.value = runList.find((r) => r.id === selectedRun.value?.id) ?? active
    }
  } finally {
    loading.value = false
  }
}

async function handleTrain() {
  training.value = true
  try {
    const res = await trainModelsApi()
    ElMessage.success(
      `训练完成（批次 ${res.run_tag}），已自动激活最优模型并刷新 ${res.predictions_refreshed} 名员工预测`,
    )
    await loadData()
  } finally {
    training.value = false
  }
}

async function handleActivate(run: MlModelRunOut) {
  activatingId.value = run.id
  try {
    const res = await activateModelRunApi(run.id)
    ElMessage.success(
      `已切换激活模型为 ${res.active_run.algorithm_name}，刷新 ${res.predictions_refreshed} 条预测`,
    )
    selectedRun.value = res.active_run
    await loadData()
  } finally {
    activatingId.value = null
  }
}

const latestBatchRuns = computed(() => {
  if (!runs.value.length) return []
  const latestTag = runs.value[0].run_tag
  return runs.value.filter((r) => r.run_tag === latestTag)
})

const compareOption = computed<echarts.EChartsCoreOption>(() => {
  const list = latestBatchRuns.value
  const metrics = [
    { key: 'accuracy', label: 'Accuracy' },
    { key: 'precision_score', label: 'Precision' },
    { key: 'recall_score', label: 'Recall' },
    { key: 'f1_score', label: 'F1-Score' },
    { key: 'roc_auc', label: 'ROC-AUC' },
  ] as const
  const colors = ['#1d4ed8', '#0d9488', '#d97706']

  return {
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
      valueFormatter: (v: unknown) => `${(Number(v) * 100).toFixed(2)}%`,
    },
    legend: { top: 0, left: 0 },
    grid: { left: 16, right: 16, top: 40, bottom: 20, containLabel: true },
    xAxis: {
      type: 'category',
      data: metrics.map((m) => m.label),
      axisLine: { lineStyle: { color: '#d4d1c7' } },
    },
    yAxis: {
      type: 'value',
      min: 0.4,
      max: 1,
      axisLabel: { formatter: (v: number) => `${(v * 100).toFixed(0)}%` },
      splitLine: { lineStyle: { color: '#f0eee8' } },
    },
    series: list.map((run, idx) => ({
      name: run.algorithm_name,
      type: 'bar',
      barMaxWidth: 26,
      itemStyle: { color: colors[idx % colors.length], borderRadius: [4, 4, 0, 0] },
      data: metrics.map((m) => Number(run[m.key].toFixed(4))),
    })),
  }
})

const confusionOption = computed<echarts.EChartsCoreOption>(() => {
  const cm = selectedRun.value?.confusion_matrix ?? [
    [0, 0],
    [0, 0],
  ]
  const matrixData = [
    [0, 1, cm[0]?.[0] ?? 0],
    [1, 1, cm[0]?.[1] ?? 0],
    [0, 0, cm[1]?.[0] ?? 0],
    [1, 0, cm[1]?.[1] ?? 0],
  ]
  const maxVal = Math.max(1, ...matrixData.map((item) => item[2]))

  return {
    tooltip: {
      position: 'top',
      formatter: (params: unknown) => {
        const p = params as { value?: [number, number, number] }
        const v = p.value ?? [0, 0, 0]
        const actual = v[1] === 1 ? '实际在职 (0)' : '实际离职 (1)'
        const pred = v[0] === 0 ? '预测留任 (0)' : '预测离职 (1)'
        return `${actual}<br/>${pred}：<strong>${v[2]}</strong> 人`
      },
    },
    grid: { left: 90, right: 24, top: 24, bottom: 48 },
    xAxis: {
      type: 'category',
      data: ['预测留任 (0)', '预测离职 (1)'],
      splitArea: { show: true },
    },
    yAxis: {
      type: 'category',
      data: ['实际离职 (1)', '实际在职 (0)'],
      splitArea: { show: true },
    },
    visualMap: {
      min: 0,
      max: maxVal,
      show: false,
      inRange: { color: ['#eff6ff', '#1d4ed8'] },
    },
    series: [
      {
        type: 'heatmap',
        data: matrixData,
        label: { show: true, fontSize: 16, fontWeight: 700 },
      },
    ],
  }
})

onMounted(loadData)
</script>

<template>
  <div v-loading="loading" class="lab-wrap">
    <section class="tp-panel lab-banner">
      <div>
        <div class="lab-title">多模型对比实验与 K-Means 聚类实验室</div>
        <div class="tp-panel-sub">
          并行训练 LogisticRegression、RandomForest、GradientBoosting（Pipeline 严格防数据泄露）与
          K-Means(k=4) + PCA(2)
        </div>
      </div>
      <div style="display: flex; gap: 10px">
        <el-button :icon="Refresh" @click="loadData">刷新记录</el-button>
        <el-button type="primary" :icon="Cpu" :loading="training" @click="handleTrain">
          重新训练三模型 + 聚类
        </el-button>
      </div>
    </section>

    <template v-if="runs.length > 0">
      <div class="lab-grid">
        <section class="tp-panel">
          <div class="tp-panel-header">
            <div>
              <h2 class="tp-panel-title">最新批次三模型评估对比</h2>
              <div class="tp-panel-sub tp-mono">
                批次：{{ latestBatchRuns[0]?.run_tag }} · 轮廓系数：{{
                  latestBatchRuns[0]?.silhouette_score.toFixed(4)
                }}
              </div>
            </div>
          </div>
          <div class="tp-panel-body">
            <EChartBox :option="compareOption" height="290px" />
          </div>
        </section>

        <section class="tp-panel">
          <div class="tp-panel-header">
            <div>
              <h2 class="tp-panel-title">
                测试集混淆矩阵（{{ selectedRun?.algorithm_name || '-' }}）
              </h2>
              <div class="tp-panel-sub">点击下方任意训练记录可切换查看对应混淆矩阵与特征权重</div>
            </div>
          </div>
          <div class="tp-panel-body">
            <EChartBox :option="confusionOption" height="290px" />
          </div>
        </section>
      </div>

      <section class="tp-panel">
        <div class="tp-panel-header">
          <div>
            <h2 class="tp-panel-title">历史训练与评估记录</h2>
            <div class="tp-panel-sub">支持随时切换线上激活模型，切换后自动全量刷新员工预测</div>
          </div>
        </div>
        <div class="tp-panel-body" style="padding: 0">
          <el-table
            :data="runs"
            highlight-current-row
            style="width: 100%"
            @row-click="(row: MlModelRunOut) => (selectedRun = row)"
          >
            <el-table-column prop="algorithm_name" label="算法模型" min-width="155">
              <template #default="{ row }">
                <span class="tp-mono" style="font-weight: 600">{{ row.algorithm_name }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="run_tag" label="训练批次" min-width="210">
              <template #default="{ row }">
                <span class="tp-mono" style="font-size: 12px">{{ row.run_tag }}</span>
              </template>
            </el-table-column>
            <el-table-column label="样本 (训/测)" width="110" align="center">
              <template #default="{ row }">{{ row.train_samples }} / {{ row.test_samples }}</template>
            </el-table-column>
            <el-table-column label="Accuracy" width="95" align="right">
              <template #default="{ row }">{{ (row.accuracy * 100).toFixed(2) }}%</template>
            </el-table-column>
            <el-table-column label="Precision" width="95" align="right">
              <template #default="{ row }">{{ (row.precision_score * 100).toFixed(2) }}%</template>
            </el-table-column>
            <el-table-column label="Recall" width="95" align="right">
              <template #default="{ row }">{{ (row.recall_score * 100).toFixed(2) }}%</template>
            </el-table-column>
            <el-table-column label="F1-Score" width="95" align="right">
              <template #default="{ row }">{{ (row.f1_score * 100).toFixed(2) }}%</template>
            </el-table-column>
            <el-table-column label="ROC-AUC" width="100" align="right">
              <template #default="{ row }">
                <strong>{{ row.roc_auc.toFixed(4) }}</strong>
              </template>
            </el-table-column>
            <el-table-column label="状态 / 操作" width="145" align="center" fixed="right">
              <template #default="{ row }">
                <el-tag v-if="row.is_active" type="success" size="small" :icon="Check">
                  当前激活
                </el-tag>
                <el-button
                  v-else
                  size="small"
                  plain
                  type="primary"
                  :loading="activatingId === row.id"
                  @click.stop="handleActivate(row)"
                >
                  设为激活
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </section>

      <section v-if="clusterStats.length > 0" class="tp-panel">
        <div class="tp-panel-header">
          <div>
            <h2 class="tp-panel-title">K-Means 四大人才画像簇特征均值对照表</h2>
            <div class="tp-panel-sub">基于聚类质心动态语义打标，辅助识别群体特征差异</div>
          </div>
        </div>
        <div class="tp-panel-body" style="padding: 0">
          <el-table :data="clusterStats" style="width: 100%">
            <el-table-column prop="cluster_label" label="人才画像标签" min-width="150">
              <template #default="{ row }">
                <strong>{{ row.cluster_label }}</strong>
              </template>
            </el-table-column>
            <el-table-column prop="employee_count" label="群体人数" width="100" align="right" />
            <el-table-column label="月均工时 (h)" align="right">
              <template #default="{ row }">{{ row.feature_means.monthly_hours.toFixed(1) }}</template>
            </el-table-column>
            <el-table-column label="月均加班 (h)" align="right">
              <template #default="{ row }">{{ row.feature_means.overtime_hours.toFixed(1) }}</template>
            </el-table-column>
            <el-table-column label="平均绩效" align="right">
              <template #default="{ row }">{{ row.feature_means.last_eval_score.toFixed(1) }}</template>
            </el-table-column>
            <el-table-column label="平均满意度" align="right">
              <template #default="{ row }">
                {{ row.feature_means.satisfaction_level.toFixed(3) }}
              </template>
            </el-table-column>
            <el-table-column label="代码活跃度" align="right">
              <template #default="{ row }">{{ row.feature_means.commit_score.toFixed(1) }}</template>
            </el-table-column>
            <el-table-column label="平均晋升间隔 (年)" align="right">
              <template #default="{ row }">
                {{ row.feature_means.years_since_promotion.toFixed(1) }}
              </template>
            </el-table-column>
          </el-table>
        </div>
      </section>
    </template>

    <el-empty v-else-if="!loading" description="尚未执行模型训练，点击右上角按钮立即训练三模型" />
  </div>
</template>

<style scoped>
.lab-wrap {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.lab-banner {
  padding: 18px 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;
}

.lab-title {
  font-size: 16px;
  font-weight: 700;
}

.lab-grid {
  display: grid;
  grid-template-columns: 1.2fr 0.8fr;
  gap: 16px;
}

@media (max-width: 1080px) {
  .lab-grid {
    grid-template-columns: 1fr;
  }
}
</style>
