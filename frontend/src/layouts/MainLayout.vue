<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  ChatDotRound,
  Cpu,
  DataAnalysis,
  SwitchButton,
  User,
  UserFilled,
  WarningFilled,
} from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()

interface NavItem {
  path: string
  label: string
  icon: unknown
  adminOnly?: boolean
}

const allNavItems: NavItem[] = [
  { path: '/dashboard', label: '全局 BI 驾驶舱', icon: DataAnalysis, adminOnly: true },
  { path: '/employees', label: '研发人才档案', icon: UserFilled, adminOnly: true },
  { path: '/risk-center', label: '离职预警与仿真', icon: WarningFilled, adminOnly: true },
  { path: '/model-lab', label: 'ML 模型实验室', icon: Cpu, adminOnly: true },
  { path: '/my-portal', label: '个人效能工作台', icon: User },
  { path: '/ai-advisor', label: 'DeepSeek AI 顾问', icon: ChatDotRound },
]

const visibleMenus = computed(() =>
  allNavItems.filter((item) => !item.adminOnly || authStore.isAdmin),
)

const activeMenu = computed(() => route.path)
const pageTitle = computed(() => (route.meta.title as string) || '工作台')

const displayName = computed(() => {
  if (authStore.user?.employee?.name) {
    return `${authStore.user.employee.name} (${authStore.user.username})`
  }
  return authStore.user?.username || '未登录'
})

function handleLogout() {
  authStore.logout()
  ElMessage.success('已安全退出登录')
  router.push('/login')
}
</script>

<template>
  <el-container class="layout-shell">
    <el-aside width="236px" class="sidebar">
      <div class="brand">
        <div class="brand-badge">TP</div>
        <div>
          <div class="brand-title">TalentPulse AI</div>
          <div class="brand-sub">研发人才画像与预警</div>
        </div>
      </div>

      <el-menu
        :default-active="activeMenu"
        router
        background-color="#0f172a"
        text-color="#cbd5e1"
        active-text-color="#ffffff"
        class="sidebar-menu"
      >
        <el-menu-item
          v-for="item in visibleMenus"
          :key="item.path"
          :index="item.path"
        >
          <el-icon><component :is="item.icon" /></el-icon>
          <span>{{ item.label }}</span>
        </el-menu-item>
      </el-menu>

      <div class="sidebar-footer">
        <el-tag size="small" :type="authStore.isAdmin ? 'warning' : 'success'" effect="dark">
          {{ authStore.isAdmin ? 'HR / 研发主管视角' : '研发员工视角' }}
        </el-tag>
      </div>
    </el-aside>

    <el-container>
      <el-header class="topbar">
        <div class="topbar-left">
          <span class="topbar-title">{{ pageTitle }}</span>
        </div>
        <div class="topbar-right">
          <span class="user-name">{{ displayName }}</span>
          <el-button
            type="danger"
            plain
            size="small"
            :icon="SwitchButton"
            @click="handleLogout"
          >
            退出登录
          </el-button>
        </div>
      </el-header>

      <el-main class="main-content">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<style scoped>
.layout-shell {
  height: 100vh;
}

.sidebar {
  background-color: var(--tp-sidebar-bg);
  color: #f8fafc;
  display: flex;
  flex-direction: column;
  border-right: 1px solid #1e293b;
}

.brand {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 20px 18px;
  border-bottom: 1px solid #1e293b;
}

.brand-badge {
  width: 36px;
  height: 36px;
  border-radius: 10px;
  background: linear-gradient(135deg, #2563eb, #06b6d4);
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 14px;
  color: #ffffff;
}

.brand-title {
  font-size: 16px;
  font-weight: 700;
  letter-spacing: 0.3px;
}

.brand-sub {
  font-size: 11px;
  color: #94a3b8;
  margin-top: 2px;
}

.sidebar-menu {
  border-right: none;
  flex: 1;
  padding-top: 10px;
}

.sidebar-menu :deep(.el-menu-item.is-active) {
  background-color: #2563eb !important;
  border-radius: 8px;
  margin: 4px 10px;
}

.sidebar-menu :deep(.el-menu-item) {
  margin: 4px 10px;
  border-radius: 8px;
  height: 44px;
}

.sidebar-footer {
  padding: 16px 18px;
  border-top: 1px solid #1e293b;
}

.topbar {
  height: 60px;
  background-color: #ffffff;
  border-bottom: 1px solid var(--tp-border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
}

.topbar-title {
  font-size: 17px;
  font-weight: 600;
}

.topbar-right {
  display: flex;
  align-items: center;
  gap: 14px;
}

.user-name {
  font-size: 14px;
  color: var(--tp-text-secondary);
}

.main-content {
  background-color: var(--tp-bg);
  padding: 22px;
  overflow-y: auto;
}
</style>
