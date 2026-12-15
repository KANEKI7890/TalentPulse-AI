<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, type FormInstance, type FormRules } from 'element-plus'
import { Lock, Ticket, User } from '@element-plus/icons-vue'
import LiquidGlass from '@/components/LiquidGlass.vue'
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
  <div class="cirrus-login-shell">
    <div class="cirrus-sky-canvas" aria-hidden="true">
      <div class="cirrus-cloud-orb is-one" />
      <div class="cirrus-cloud-orb is-two" />
    </div>

    <div class="login-stage">
      <section class="sky-hero">
        <div class="sky-brand">
          <span class="sky-mark" aria-hidden="true">
            <svg width="17" height="17" viewBox="0 0 24 24" fill="none">
              <path
                d="M3 12h4.2l2.3-6.5 4.2 13 2.5-6.5H21"
                stroke="currentColor"
                stroke-width="2.2"
                stroke-linecap="round"
                stroke-linejoin="round"
              />
            </svg>
          </span>
          <span class="sky-brand-text">TalentPulse AI</span>
        </div>

        <h1 class="sky-headline">
          企业研发人才画像与<br />员工离职风险预警平台
        </h1>
        <p class="sky-lead">
          以晴朗直观的决策视野，融合机器学习多模型预测、K-Means 群体画像、实时
          What-If 留人沙盘与 DeepSeek 流式面谈顾问。
        </p>

        <div class="cirrus-pill-grid">
          <div class="capability-pill">
            <span class="cap-dot is-sky" />
            <span>LR · RF · GBDT 三模型对比与归因</span>
          </div>
          <div class="capability-pill">
            <span class="cap-dot is-citrus" />
            <span>调薪减负 What-If 策略实时推演</span>
          </div>
          <div class="capability-pill">
            <span class="cap-dot is-meadow" />
            <span>DeepSeek 流式 1v1 留任与成长顾问</span>
          </div>
        </div>
      </section>

      <LiquidGlass
        :radius="30"
        :bevel-depth="18"
        :scale="36"
        :aberration="2.2"
        :frost="14"
        :tint="0.58"
        class="glass-auth-vessel"
      >
        <div class="auth-inner">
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
                    placeholder="用户名（admin / emp001）"
                    :prefix-icon="User"
                  />
                </el-form-item>
                <el-form-item prop="password">
                  <el-input
                    v-model="loginForm.password"
                    type="password"
                    show-password
                    placeholder="密码"
                    :prefix-icon="Lock"
                  />
                </el-form-item>
                <el-form-item style="margin-bottom: 14px">
                  <el-button
                    type="primary"
                    :loading="submitting"
                    class="obsidian-cta"
                    @click="handleLogin"
                  >
                    进入工作台
                  </el-button>
                </el-form-item>
              </el-form>

              <div class="quick-demo">
                <span class="quick-label">快速填充体验账号</span>
                <div class="quick-pills">
                  <button type="button" class="quick-pill" @click="fillDemo('admin')">
                    <span class="cap-dot is-citrus" />
                    <span>主管视角</span>
                    <span class="tp-mono">admin</span>
                  </button>
                  <button type="button" class="quick-pill" @click="fillDemo('employee')">
                    <span class="cap-dot is-meadow" />
                    <span>员工视角</span>
                    <span class="tp-mono">emp001</span>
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
                    class="obsidian-cta"
                    @click="handleRegister"
                  >
                    注册普通员工账号
                  </el-button>
                </el-form-item>
              </el-form>
            </el-tab-pane>
          </el-tabs>

          <div class="health-pill">
            <span v-if="healthLoading" class="health-muted">正在探测后端服务...</span>
            <template v-else-if="healthInfo">
              <span
                class="cap-dot"
                :class="healthInfo.database === 'connected' ? 'is-meadow' : 'is-rose'"
              />
              <span class="tp-num">
                API 在线 · MySQL {{ healthInfo.database }} · 样本
                {{ healthInfo.employee_count }} 人 · ML
                {{ healthInfo.ml_model_ready ? '已激活' : '待训练' }}
              </span>
            </template>
            <template v-else>
              <span class="cap-dot is-rose" />
              <span>未连接到后端 API（请启动 8000 端口服务）</span>
            </template>
          </div>
        </div>
      </LiquidGlass>
    </div>
  </div>
</template>

<style scoped>
.cirrus-login-shell {
  position: relative;
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 28px;
}

.login-stage {
  position: relative;
  z-index: 1;
  width: 100%;
  max-width: 1060px;
  display: grid;
  grid-template-columns: 1.12fr 0.92fr;
  gap: 52px;
  align-items: center;
}

.sky-brand {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 24px;
}

.sky-mark {
  width: 36px;
  height: 36px;
  border-radius: 999px;
  background: var(--cirrus-obsidian);
  color: #ffffff;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.sky-brand-text {
  font-size: 16px;
  font-weight: 500;
  letter-spacing: -0.025em;
  color: var(--cirrus-obsidian);
}

.sky-headline {
  margin: 0 0 18px;
  font-size: 38px;
  font-weight: 500;
  line-height: 1.24;
  letter-spacing: -0.035em;
  color: var(--cirrus-obsidian);
}

.sky-lead {
  margin: 0 0 28px;
  font-size: 15px;
  line-height: 1.72;
  color: var(--cirrus-ink-secondary);
  max-width: 50ch;
}

.cirrus-pill-grid {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 10px;
}

.capability-pill {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  padding: 9px 16px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.78);
  border: 1px solid rgba(255, 255, 255, 0.96);
  box-shadow: 0 6px 18px -10px rgba(14, 58, 109, 0.14);
  font-size: 13.5px;
  color: var(--cirrus-ink);
}

.cap-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}
.cap-dot.is-sky {
  background: var(--cirrus-sky);
}
.cap-dot.is-citrus {
  background: var(--cirrus-citrus);
}
.cap-dot.is-meadow {
  background: var(--cirrus-meadow);
}
.cap-dot.is-rose {
  background: var(--cirrus-rose);
}

.auth-inner {
  padding: 28px 30px 22px;
}

.obsidian-cta {
  width: 100%;
  height: 44px;
  font-size: 14.5px;
}

.quick-demo {
  padding-top: 14px;
  border-top: 1px solid var(--cirrus-hairline);
}

.quick-label {
  display: block;
  font-size: 12px;
  color: var(--cirrus-ink-muted);
  margin-bottom: 10px;
}

.quick-pills {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}

.quick-pill {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 7px;
  padding: 8px 12px;
  border-radius: 999px;
  border: 1px solid rgba(148, 163, 184, 0.25);
  background: rgba(255, 255, 255, 0.78);
  color: var(--cirrus-ink);
  font-size: 12.5px;
  font-weight: 500;
  cursor: pointer;
  transition: transform 140ms ease, background-color 140ms ease, border-color 140ms ease;
}

.quick-pill:hover {
  background: #ffffff;
  border-color: var(--cirrus-obsidian);
  transform: translateY(-1px);
}

.quick-pill .tp-mono {
  color: var(--cirrus-sky);
  font-size: 11.5px;
}

.health-pill {
  margin-top: 18px;
  padding: 7px 14px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.65);
  border: 1px solid rgba(255, 255, 255, 0.9);
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  font-size: 12px;
  color: var(--cirrus-ink-secondary);
}

.health-muted {
  color: var(--cirrus-ink-muted);
}

@media (max-width: 880px) {
  .login-stage {
    grid-template-columns: 1fr;
    gap: 28px;
  }
  .sky-headline {
    font-size: 30px;
  }
}
</style>
