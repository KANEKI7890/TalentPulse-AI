<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  ChatDotRound,
  Cpu,
  DataAnalysis,
  Expand,
  Fold,
  SwitchButton,
  User,
  UserFilled,
  WarningFilled,
} from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const collapsed = ref(false)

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
  { path: '/ai-advisor', label: 'DeepSeek 顾问', icon: ChatDotRound },
]

const visibleMenus = computed(() =>
  allNavItems.filter((item) => !item.adminOnly || authStore.isAdmin),
)

const activeMenu = computed(() => route.path)
const pageTitle = computed(() => (route.meta.title as string) || '工作台')

const displayName = computed(() => {
  if (authStore.user?.employee?.name) {
    return `${authStore.user.employee.name}`
  }
  return authStore.user?.username || '未登录'
})

const userSubTag = computed(() => {
  if (authStore.user?.employee?.emp_no) {
    return authStore.user.employee.emp_no
  }
  return authStore.isAdmin ? 'ADMIN' : 'EMPLOYEE'
})

function handleLogout() {
  authStore.logout()
  ElMessage.success('已安全退出登录')
  router.push('/login')
}
</script>

<template>
  <el-container class="layout-shell">
    <el-aside :width="collapsed ? '68px' : '228px'" class="sidebar">
      <div class="brand" :class="{ 'is-collapsed': collapsed }">
        <div class="brand-mark" aria-hidden="true">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
            <path
              d="M3 12h4.2l2.3-6.5 4.2 13 2.5-6.5H21"
              stroke="currentColor"
              stroke-width="2.2"
              stroke-linecap="round"
              stroke-linejoin="round"
            />
          </svg>
        </div>
        <div v-if="!collapsed" class="brand-copy">
          <div class="brand-title">TalentPulse</div>
          <div class="brand-sub">研发人才决策台</div>
        </div>
      </div>

      <nav class="nav-rail" aria-label="主导航">
        <router-link
          v-for="item in visibleMenus"
          :key="item.path"
          :to="item.path"
          class="nav-item"
          :class="{ 'is-active': activeMenu === item.path, 'is-collapsed': collapsed }"
          :title="collapsed ? item.label : undefined"
        >
          <el-icon class="nav-icon"><component :is="item.icon" /></el-icon>
          <span v-if="!collapsed" class="nav-label">{{ item.label }}</span>
          <span v-if="!collapsed && activeMenu === item.path" class="active-dot" />
        </router-link>
      </nav>

      <div class="sidebar-footer" :class="{ 'is-collapsed': collapsed }">
        <div v-if="!collapsed" class="role-strip">
          <span class="role-dot" :class="authStore.isAdmin ? 'is-admin' : 'is-emp'" />
          <span class="role-text">
            {{ authStore.isAdmin ? 'HR / 研发主管视角' : '研发员工视角' }}
          </span>
        </div>
        <button
          type="button"
          class="collapse-btn"
          :title="collapsed ? '展开侧栏' : '收起侧栏'"
          @click="collapsed = !collapsed"
        >
          <el-icon><component :is="collapsed ? Expand : Fold" /></el-icon>
        </button>
      </div>
    </el-aside>

    <el-container class="workspace-col">
      <el-header class="topbar">
        <div class="topbar-left">
          <h1 class="topbar-title">{{ pageTitle }}</h1>
        </div>
        <div class="topbar-right">
          <div class="identity-pill">
            <span class="identity-name">{{ displayName }}</span>
            <span class="identity-code tp-mono">{{ userSubTag }}</span>
          </div>
          <el-button
            size="small"
            plain
            :icon="SwitchButton"
            class="logout-btn"
            @click="handleLogout"
          >
            退出
          </el-button>
        </div>
      </el-header>

      <el-main class="main-content">
        <router-view v-slot="{ Component }">
          <Transition name="tp-fade" mode="out-in">
            <component :is="Component" />
          </Transition>
        </router-view>
      </el-main>
    </el-container>
  </el-container>
</template>

<style scoped>
.layout-shell {
  height: 100vh;
  overflow: hidden;
}

.sidebar {
  background-color: var(--tp-sidebar-bg);
  color: #f4f4f5;
  display: flex;
  flex-direction: column;
  border-right: 1px solid var(--tp-sidebar-border);
  transition: width 180ms cubic-bezier(0.22, 1, 0.36, 1);
  overflow: hidden;
}

.brand {
  height: 58px;
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 0 16px;
  border-bottom: 1px solid var(--tp-sidebar-border);
  flex-shrink: 0;
}

.brand.is-collapsed {
  justify-content: center;
  padding: 0;
}

.brand-mark {
  width: 32px;
  height: 32px;
  border-radius: 8px;
  background: var(--tp-primary);
  color: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.brand-title {
  font-size: 15px;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: #f8fafc;
  line-height: 1.2;
}

.brand-sub {
  font-size: 11px;
  color: #71717a;
  margin-top: 2px;
}

.nav-rail {
  flex: 1;
  padding: 12px 10px;
  display: flex;
  flex-direction: column;
  gap: 3px;
  overflow-y: auto;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 10px;
  height: 39px;
  padding: 0 12px;
  border-radius: 7px;
  color: var(--tp-sidebar-text);
  text-decoration: none;
  font-size: 13.5px;
  font-weight: 500;
  transition: background-color 140ms ease, color 140ms ease;
}

.nav-item.is-collapsed {
  justify-content: center;
  padding: 0;
}

.nav-item:hover {
  background-color: #1c1e24;
  color: #e4e4e7;
}

.nav-item.is-active {
  background-color: var(--tp-sidebar-active);
  color: var(--tp-sidebar-text-active);
}

.nav-icon {
  font-size: 16px;
  flex-shrink: 0;
}

.nav-label {
  flex: 1;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.active-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #3b82f6;
  flex-shrink: 0;
}

.sidebar-footer {
  height: 52px;
  padding: 0 14px;
  border-top: 1px solid var(--tp-sidebar-border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.sidebar-footer.is-collapsed {
  justify-content: center;
  padding: 0;
}

.role-strip {
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 12px;
  color: #a1a1aa;
  min-width: 0;
}

.role-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  flex-shrink: 0;
}
.role-dot.is-admin {
  background: #f59e0b;
}
.role-dot.is-emp {
  background: #10b981;
}

.role-text {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.collapse-btn {
  width: 28px;
  height: 28px;
  border: 1px solid #2b2d35;
  background: transparent;
  color: #a1a1aa;
  border-radius: 6px;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  transition: background-color 140ms ease, color 140ms ease;
}

.collapse-btn:hover {
  background: #22242a;
  color: #f4f4f5;
}

.workspace-col {
  min-width: 0;
  background-color: var(--tp-bg);
}

.topbar {
  height: 58px;
  background-color: var(--tp-surface);
  border-bottom: 1px solid var(--tp-border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  flex-shrink: 0;
}

.topbar-title {
  margin: 0;
  font-size: 15.5px;
  font-weight: 650;
  color: var(--tp-text-main);
  letter-spacing: -0.015em;
}

.topbar-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.identity-pill {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 4px 10px;
  border-radius: 7px;
  background: var(--tp-bg);
  border: 1px solid var(--tp-border);
}

.identity-name {
  font-size: 13px;
  font-weight: 500;
  color: var(--tp-text-main);
}

.identity-code {
  font-size: 11px;
  color: var(--tp-text-muted);
  padding-left: 8px;
  border-left: 1px solid var(--tp-border);
}

.main-content {
  padding: 20px 24px 28px;
  overflow-y: auto;
  overflow-x: hidden;
}
</style>
