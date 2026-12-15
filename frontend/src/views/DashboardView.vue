<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { fetchHealthApi, type HealthResponse } from '@/api/auth'
import { useAuthStore } from '@/stores/auth'

const authStore = useAuthStore()
const health = ref<HealthResponse | null>(null)
const loading = ref(true)

onMounted(async () => {
  try {
    health.value = await fetchHealthApi()
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="dashboard-page">
    <el-alert
      type="info"
      :closable="false"
      show-icon
      title="M1 工程底座与登录鉴权已就绪"
      description="当前已打通 Vue 3 + FastAPI + MySQL 8.4 + JWT RBAC 鉴权闭环。M2/M3 阶段将在此页面接入 ECharts BI 驾驶舱、员工 CRUD 及双引擎 AI 能力。"
      style="margin-bottom: 20px"
    />

    <el-row :gutter="16" v-loading="loading">
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="kpi-card">
          <div class="kpi-label">系统当前角色</div>
          <div class="kpi-value">{{ authStore.user?.role?.toUpperCase() || '-' }}</div>
          <div class="kpi-sub">账号：{{ authStore.user?.username }}</div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="kpi-card">
          <div class="kpi-label">研发样本库规模</div>
          <div class="kpi-value">{{ health?.employee_count ?? '-' }}</div>
          <div class="kpi-sub">5 个研发部门仿真人员</div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="kpi-card">
          <div class="kpi-label">MySQL 数据库状态</div>
          <div class="kpi-value">{{ health?.database === 'connected' ? '已连通' : '异常' }}</div>
          <div class="kpi-sub">服务状态：{{ health?.status || '-' }}</div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="kpi-card">
          <div class="kpi-label">ML 模型就绪状态</div>
          <div class="kpi-value">{{ health?.ml_model_ready ? '已激活' : '待训练' }}</div>
          <div class="kpi-sub">将在 M2.2 阶段完成三模型训练</div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<style scoped>
.kpi-card {
  border-radius: 12px;
  margin-bottom: 16px;
}

.kpi-label {
  font-size: 13px;
  color: #64748b;
}

.kpi-value {
  font-size: 26px;
  font-weight: 700;
  color: #0f172a;
  margin: 8px 0 4px;
}

.kpi-sub {
  font-size: 12px;
  color: #94a3b8;
}
</style>
