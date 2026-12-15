<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, type FormInstance, type FormRules } from 'element-plus'
import { Lock, Ticket, User } from '@element-plus/icons-vue'
import { fetchHealthApi, type HealthResponse } from '@/api/auth'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()

const activeTab = ref<'login' | 'register'>('login')
const submitting = ref(false)
const healthInfo = ref<HealthResponse | null>(null)
const healthLoading = ref(true)

const loginFormRef = ref<FormInstance>()
const registerFormRef = ref<FormInstance>()

const loginForm = reactive({
  username: '',
  password: '',
})

const registerForm = reactive({
  username: '',
  password: '',
  confirmPassword: '',
  emp_no: '',
})

const loginRules: FormRules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

const registerRules: FormRules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 32, message: '用户名长度需为 3~32 位', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码至少 6 位', trigger: 'blur' },
  ],
  confirmPassword: [
    { required: true, message: '请再次输入密码', trigger: 'blur' },
    {
      validator: (_rule, value, callback) => {
        if (value !== registerForm.password) {
          callback(new Error('两次输入的密码不一致'))
        } else {
          callback()
        }
      },
      trigger: 'blur',
    },
  ],
}

async function checkBackendHealth() {
  healthLoading.value = true
  try {
    healthInfo.value = await fetchHealthApi()
  } catch {
    healthInfo.value = null
  } finally {
    healthLoading.value = false
  }
}

function fillDemo(type: 'admin' | 'employee') {
  activeTab.value = 'login'
  if (type === 'admin') {
    loginForm.username = 'admin'
    loginForm.password = 'Admin@123'
  } else {
    loginForm.username = 'emp001'
    loginForm.password = 'Emp@123'
  }
}

async function handleLogin() {
  const valid = await loginFormRef.value?.validate().catch(() => false)
  if (!valid) return

  submitting.value = true
  try {
    await authStore.login({
      username: loginForm.username.trim(),
      password: loginForm.password,
    })
    ElMessage.success('登录成功')
    const redirect = route.query.redirect as string | undefined
    await router.push(redirect || authStore.homePath)
  } finally {
    submitting.value = false
  }
}

async function handleRegister() {
  const valid = await registerFormRef.value?.validate().catch(() => false)
  if (!valid) return

  submitting.value = true
  try {
    await authStore.register({
      username: registerForm.username,
      password: registerForm.password,
      emp_no: registerForm.emp_no,
    })
    ElMessage.success('注册成功，请使用新账号登录')
    loginForm.username = registerForm.username.trim()
    loginForm.password = ''
    activeTab.value = 'login'
  } finally {
    submitting.value = false
  }
}

onMounted(() => {
  checkBackendHealth()
})
</script>

<template>
  <div class="login-shell">
    <div class="login-grid">
      <section class="editorial-side">
        <div class="brand-lockup">
          <span class="brand-square" aria-hidden="true">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
              <path
                d="M3 12h4.2l2.3-6.5 4.2 13 2.5-6.5H21"
                stroke="currentColor"
                stroke-width="2.2"
                stroke-linecap="round"
                stroke-linejoin="round"
              />
            </svg>
          </span>
          <span class="brand-name">TalentPulse AI</span>
        </div>

        <h1 class="headline">
          研发人才画像与<br />员工离职风险预警平台
        </h1>
        <p class="lead">
          将机器学习多模型预测、K-Means 人才状态聚类、交互式 What-If
          留人策略仿真与 DeepSeek 流式面谈决策整合于同一工程工作台。
        </p>

        <div class="spec-table">
          <div class="spec-row">
            <span class="spec-key">风险预测引擎</span>
            <span class="spec-val">LogisticRegression · RandomForest · GBDT 对比评估</span>
          </div>
          <div class="spec-row">
            <span class="spec-key">策略仿真沙盘</span>
            <span class="spec-val">调薪、减加班、项目调整与晋升重置的实时概率推演</span>
          </div>
          <div class="spec-row">
            <span class="spec-key">大模型决策辅助</span>
            <span class="spec-val">基于 Top-5 风险归因流式生成 1v1 留任面谈与成长方案</span>
          </div>
          <div class="spec-row">
            <span class="spec-key">RBAC 隐私边界</span>
            <span class="spec-val">主管全局分析与员工个人效能视角严格隔离</span>
          </div>
        </div>
      </section>

      <section class="auth-panel tp-panel">
        <el-tabs v-model="activeTab" stretch>
          <el-tab-pane label="账号登录" name="login">
            <el-form
              ref="loginFormRef"
              :model="loginForm"
              :rules="loginRules"
              size="large"
              @keyup.enter="handleLogin"
            >
              <el-form-item prop="username">
                <el-input
                  v-model="loginForm.username"
                  placeholder="请输入用户名（admin / emp001）"
                  :prefix-icon="User"
                />
              </el-form-item>
              <el-form-item prop="password">
                <el-input
                  v-model="loginForm.password"
                  type="password"
                  show-password
                  placeholder="请输入密码"
                  :prefix-icon="Lock"
                />
              </el-form-item>
              <el-form-item style="margin-bottom: 14px">
                <el-button
                  type="primary"
                  :loading="submitting"
                  class="submit-btn"
                  @click="handleLogin"
                >
                  进入工作台
                </el-button>
              </el-form-item>
            </el-form>

            <div class="demo-bar">
              <span class="demo-label">快速体验角色</span>
              <div class="demo-btns">
                <button type="button" class="demo-chip" @click="fillDemo('admin')">
                  主管视角 <span class="tp-mono">admin</span>
                </button>
                <button type="button" class="demo-chip" @click="fillDemo('employee')">
                  员工视角 <span class="tp-mono">emp001</span>
                </button>
              </div>
            </div>
          </el-tab-pane>

          <el-tab-pane label="员工注册" name="register">
            <el-form
              ref="registerFormRef"
              :model="registerForm"
              :rules="registerRules"
              size="large"
              @keyup.enter="handleRegister"
            >
              <el-form-item prop="username">
                <el-input
                  v-model="registerForm.username"
                  placeholder="设置用户名（3~32 位）"
                  :prefix-icon="User"
                />
              </el-form-item>
              <el-form-item prop="password">
                <el-input
                  v-model="registerForm.password"
                  type="password"
                  show-password
                  placeholder="设置密码（至少 6 位）"
                  :prefix-icon="Lock"
                />
              </el-form-item>
              <el-form-item prop="confirmPassword">
                <el-input
                  v-model="registerForm.confirmPassword"
                  type="password"
                  show-password
                  placeholder="确认密码"
                  :prefix-icon="Lock"
                />
              </el-form-item>
              <el-form-item prop="emp_no">
                <el-input
                  v-model="registerForm.emp_no"
                  placeholder="绑定已有工号（选填，如 EMP0002）"
                  :prefix-icon="Ticket"
                />
              </el-form-item>
              <el-form-item style="margin-bottom: 8px">
                <el-button
                  type="primary"
                  :loading="submitting"
                  class="submit-btn"
                  @click="handleRegister"
                >
                  注册普通员工账号
                </el-button>
              </el-form-item>
            </el-form>
          </el-tab-pane>
        </el-tabs>

        <div class="health-bar">
          <span v-if="healthLoading" class="health-muted">正在探测 FastAPI 后端状态...</span>
          <template v-else-if="healthInfo">
            <span
              class="status-dot"
              :class="healthInfo.database === 'connected' ? 'is-ok' : 'is-err'"
            />
            <span class="health-text tp-num">
              API 在线 · MySQL {{ healthInfo.database }} · 样本
              {{ healthInfo.employee_count }} 人 · ML
              {{ healthInfo.ml_model_ready ? '已激活' : '待训练' }}
            </span>
          </template>
          <template v-else>
            <span class="status-dot is-err" />
            <span class="health-text">未连接到后端 API（请确认 8000 端口服务已启动）</span>
          </template>
        </div>
      </section>
    </div>
  </div>
</template>

<style scoped>
.login-shell {
  min-height: 100vh;
  background-color: var(--tp-bg);
  background-image: radial-gradient(#d6d3cb 1px, transparent 1px);
  background-size: 24px 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 28px;
}

.login-grid {
  width: 100%;
  max-width: 1020px;
  display: grid;
  grid-template-columns: 1.15fr 0.9fr;
  gap: 44px;
  align-items: center;
}

.brand-lockup {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 22px;
}

.brand-square {
  width: 34px;
  height: 34px;
  border-radius: 8px;
  background: var(--tp-sidebar-bg);
  color: #ffffff;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.brand-name {
  font-size: 16px;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--tp-text-main);
}

.headline {
  margin: 0 0 16px;
  font-size: 32px;
  font-weight: 700;
  line-height: 1.28;
  letter-spacing: -0.025em;
  color: #111827;
}

.lead {
  margin: 0 0 28px;
  font-size: 14.5px;
  line-height: 1.7;
  color: var(--tp-text-secondary);
  max-width: 54ch;
}

.spec-table {
  border-top: 1px solid var(--tp-border-strong);
}

.spec-row {
  display: grid;
  grid-template-columns: 112px 1fr;
  gap: 14px;
  padding: 11px 0;
  border-bottom: 1px solid var(--tp-border);
  font-size: 13px;
}

.spec-key {
  font-weight: 600;
  color: var(--tp-text-main);
}

.spec-val {
  color: var(--tp-text-secondary);
}

.auth-panel {
  padding: 26px 28px 20px;
  box-shadow: 0 12px 30px -16px rgba(15, 23, 42, 0.14);
}

.submit-btn {
  width: 100%;
  font-weight: 600;
}

.demo-bar {
  padding-top: 14px;
  border-top: 1px solid var(--tp-border);
}

.demo-label {
  display: block;
  font-size: 12px;
  color: var(--tp-text-muted);
  margin-bottom: 10px;
}

.demo-btns {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}

.demo-chip {
  border: 1px solid var(--tp-border);
  background: var(--tp-bg);
  color: var(--tp-text-main);
  border-radius: 7px;
  padding: 8px 10px;
  font-size: 12.5px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: space-between;
  transition: border-color 140ms ease, background-color 140ms ease;
}

.demo-chip:hover {
  border-color: var(--tp-primary);
  background: var(--tp-primary-soft);
}

.demo-chip .tp-mono {
  font-size: 11.5px;
  color: var(--tp-primary);
}

.health-bar {
  margin-top: 18px;
  padding-top: 12px;
  border-top: 1px solid var(--tp-border);
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  font-size: 12px;
  color: var(--tp-text-secondary);
}

.health-muted {
  color: var(--tp-text-muted);
}

.status-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  flex-shrink: 0;
}
.status-dot.is-ok {
  background: var(--tp-risk-low);
}
.status-dot.is-err {
  background: var(--tp-risk-high);
}

@media (max-width: 860px) {
  .login-grid {
    grid-template-columns: 1fr;
    gap: 24px;
  }
}
</style>
