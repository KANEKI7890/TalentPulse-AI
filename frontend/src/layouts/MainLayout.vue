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
import LiquidGlass from '@/components/LiquidGlass.vue'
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
  { path: '/dashboard', label: 'BI 驾驶舱', icon: DataAnalysis, adminOnly: true },
  { path: '/employees', label: '人才档案', icon: UserFilled, adminOnly: true },
  { path: '/risk-center', label: '预警仿真', icon: WarningFilled, adminOnly: true },
  { path: '/model-lab', label: 'ML 实验室', icon: Cpu, adminOnly: true },
  { path: '/my-portal', label: '个人工作台', icon: User },
  { path: '/ai-advisor', label: 'DeepSeek 顾问', icon: ChatDotRound },
]

const visibleMenus = computed(() =>
  allNavItems.filter((item) => !item.adminOnly || authStore.isAdmin),
)

const activeMenu = computed(() => route.path)

const displayName = computed(() => {
  if (authStore.user?.employee?.name) {
    return authStore.user.employee.name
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
  <div class="cirrus-app">
    <div class="cirrus-sky-canvas" aria-hidden="true">
      <div class="cirrus-cloud-orb is-one" />
      <div class="cirrus-cloud-orb is-two" />
    </div>

    <header class="dock-wrapper">
      <LiquidGlass
        tag="div"
        :radius="999"
        :bevel-depth="11"
        :scale="24"
        :aberration="1.6"
        :frost="12"
        :tint="0.54"
        class="top-dock"
      >
        <div class="dock-inner">
          <router-link :to="authStore.homePath" class="dock-brand">
            <span class="brand-orb" aria-hidden="true">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none">
                <path
                  d="M3 12h4.2l2.3-6.5 4.2 13 2.5-6.5H21"
                  stroke="currentColor"
                  stroke-width="2.2"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                />
              </svg>
            </span>
            <span class="brand-wordmark">TalentPulse</span>
          </router-link>

          <nav class="dock-nav" aria-label="主导航">
            <router-link
              v-for="item in visibleMenus"
              :key="item.path"
              :to="item.path"
              class="dock-link"
              :class="{ 'is-active': activeMenu === item.path }"
            >
              <el-icon class="dock-icon"><component :is="item.icon" /></el-icon>
              <span>{{ item.label }}</span>
            </router-link>
          </nav>

          <div class="dock-right">
            <div class="identity-capsule">
              <span
                class="role-dot"
                :class="authStore.isAdmin ? 'is-admin' : 'is-emp'"
                :title="authStore.isAdmin ? 'HR / 研发主管视角' : '研发员工视角'"
              />
              <span class="identity-name">{{ displayName }}</span>
              <span class="identity-code tp-mono">{{ userSubTag }}</span>
            </div>

            <button
              type="button"
              class="logout-pill"
              title="退出登录"
              @click="handleLogout"
            >
              <el-icon><SwitchButton /></el-icon>
              <span>退出</span>
            </button>
          </div>
        </div>
      </LiquidGlass>
    </header>

    <main class="cirrus-main">
      <router-view v-slot="{ Component }">
        <Transition name="tp-fade" mode="out-in">
          <component :is="Component" />
        </Transition>
      </router-view>
    </main>
  </div>
</template>

<style scoped>
.cirrus-app {
  position: relative;
  min-height: 100vh;
}

.dock-wrapper {
  position: sticky;
  top: 14px;
  z-index: 90;
  padding: 0 24px;
  max-width: 1420px;
  margin: 0 auto;
}

.top-dock {
  width: 100%;
}

.dock-inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  padding: 8px 12px 8px 16px;
}

.dock-brand {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  text-decoration: none;
  color: var(--cirrus-obsidian);
  flex-shrink: 0;
}

.brand-orb {
  width: 32px;
  height: 32px;
  border-radius: 999px;
  background: var(--cirrus-obsidian);
  color: #ffffff;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.brand-wordmark {
  font-size: 15.5px;
  font-weight: 500;
  letter-spacing: -0.025em;
}

.dock-nav {
  display: flex;
  align-items: center;
  gap: 4px;
  overflow-x: auto;
  scrollbar-width: none;
}

.dock-nav::-webkit-scrollbar {
  display: none;
}

.dock-link {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 7px 14px;
  border-radius: 999px;
  text-decoration: none;
  font-size: 13px;
  font-weight: 500;
  color: var(--cirrus-ink-secondary);
  white-space: nowrap;
  transition: background-color 160ms ease, color 160ms ease, transform 150ms ease;
}

.dock-link:hover {
  color: var(--cirrus-obsidian);
  background: rgba(255, 255, 255, 0.72);
}

.dock-link.is-active {
  background: var(--cirrus-obsidian);
  color: #ffffff;
  box-shadow: 0 6px 16px -6px rgba(11, 13, 18, 0.45);
}

.dock-icon {
  font-size: 14.5px;
}

.dock-right {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.identity-capsule {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 5px 12px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.7);
  border: 1px solid rgba(255, 255, 255, 0.9);
  font-size: 12.5px;
}

.role-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
}

.role-dot.is-admin {
  background: var(--cirrus-citrus);
}

.role-dot.is-emp {
  background: var(--cirrus-meadow);
}

.identity-name {
  font-weight: 500;
  color: var(--cirrus-ink);
}

.identity-code {
  font-size: 11px;
  color: var(--cirrus-ink-muted);
  padding-left: 7px;
  border-left: 1px solid var(--cirrus-hairline);
}

.logout-pill {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 6px 12px;
  border-radius: 999px;
  border: 1px solid rgba(148, 163, 184, 0.25);
  background: rgba(255, 255, 255, 0.72);
  color: var(--cirrus-ink-secondary);
  font-size: 12.5px;
  font-weight: 500;
  cursor: pointer;
  transition: background-color 150ms ease, color 150ms ease, border-color 150ms ease;
}

.logout-pill:hover {
  background: var(--cirrus-rose-soft);
  color: #be123c;
  border-color: var(--cirrus-rose-border);
}

.cirrus-main {
  position: relative;
  z-index: 1;
  max-width: 1420px;
  margin: 0 auto;
  padding: 20px 24px 48px;
}

@media (max-width: 1024px) {
  .dock-wrapper {
    padding: 0 12px;
  }
  .dock-inner {
    flex-wrap: wrap;
    border-radius: 24px;
  }
  .cirrus-main {
    padding: 16px 14px 36px;
  }
}
</style>
