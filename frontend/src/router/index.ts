import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'

declare module 'vue-router' {
  interface RouteMeta {
    public?: boolean
    title?: string
    roles?: string[]
    phase?: string
  }
}

const routes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/LoginView.vue'),
    meta: { public: true, title: '登录与注册' },
  },
  {
    path: '/',
    component: () => import('@/layouts/MainLayout.vue'),
    children: [
      {
        path: '',
        redirect: () => {
          const authStore = useAuthStore()
          return authStore.homePath
        },
      },
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('@/views/DashboardView.vue'),
        meta: { roles: ['admin'], title: '全局 BI 驾驶舱' },
      },
      {
        path: 'employees',
        name: 'Employees',
        component: () => import('@/views/PlaceholderView.vue'),
        meta: { roles: ['admin'], title: '研发人才档案管理', phase: 'M2.1' },
      },
      {
        path: 'risk-center',
        name: 'RiskCenter',
        component: () => import('@/views/PlaceholderView.vue'),
        meta: {
          roles: ['admin'],
          title: '离职风险预警与 What-If 仿真',
          phase: 'M2.2 / M3',
        },
      },
      {
        path: 'model-lab',
        name: 'ModelLab',
        component: () => import('@/views/PlaceholderView.vue'),
        meta: { roles: ['admin'], title: '机器学习模型实验室', phase: 'M2.2 / M3' },
      },
      {
        path: 'ai-advisor',
        name: 'AiAdvisor',
        component: () => import('@/views/PlaceholderView.vue'),
        meta: {
          roles: ['admin', 'employee'],
          title: 'DeepSeek 智能决策顾问',
          phase: 'M3',
        },
      },
      {
        path: 'my-portal',
        name: 'MyPortal',
        component: () => import('@/views/MyPortalView.vue'),
        meta: { roles: ['admin', 'employee'], title: '个人效能工作台' },
      },
    ],
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/',
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach(async (to) => {
  const authStore = useAuthStore()

  if (authStore.token && !authStore.user) {
    try {
      await authStore.loadCurrentUser()
    } catch {
      authStore.logout()
      return '/login'
    }
  }

  if (to.meta.public) {
    if (authStore.isAuthenticated && to.path === '/login') {
      return authStore.homePath
    }
    return true
  }

  if (!authStore.isAuthenticated) {
    return {
      path: '/login',
      query: { redirect: to.fullPath },
    }
  }

  const allowedRoles = to.meta.roles
  if (allowedRoles && authStore.user && !allowedRoles.includes(authStore.user.role)) {
    ElMessage.warning('当前角色无权访问该页面，已返回专属工作台')
    return authStore.homePath
  }

  return true
})

export default router
