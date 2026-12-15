<script setup lang="ts">
import { computed } from 'vue'
import { useAuthStore } from '@/stores/auth'

const authStore = useAuthStore()
const emp = computed(() => authStore.user?.employee)
</script>

<template>
  <div class="portal-page">
    <el-alert
      type="success"
      :closable="false"
      show-icon
      title="员工个人效能工作台（隐私边界已激活）"
      description="根据平台 RBAC 数据安全规范，员工个人工作台仅展示本人工作负载、效能对比与成长建议，不展示任何管理层离职风险评分或他人敏感数据。"
      style="margin-bottom: 20px"
    />

    <el-card shadow="hover" class="profile-card">
      <template #header>
        <span class="card-title">个人研发档案摘要</span>
      </template>

      <el-descriptions v-if="emp" :column="3" border>
        <el-descriptions-item label="姓名">{{ emp.name }}</el-descriptions-item>
        <el-descriptions-item label="工号">{{ emp.emp_no }}</el-descriptions-item>
        <el-descriptions-item label="职级">
          <el-tag size="small">{{ emp.job_level }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="岗位">{{ emp.job_title }}</el-descriptions-item>
        <el-descriptions-item label="所属部门 ID">{{ emp.dept_id }}</el-descriptions-item>
        <el-descriptions-item label="登录账号">{{ authStore.user?.username }}</el-descriptions-item>
      </el-descriptions>

      <el-empty v-else description="当前账号暂未绑定具体员工档案（可通过注册填写工号或管理员视角查看全员数据）" />
    </el-card>
  </div>
</template>

<style scoped>
.profile-card {
  border-radius: 12px;
}

.card-title {
  font-weight: 600;
  font-size: 15px;
}
</style>
