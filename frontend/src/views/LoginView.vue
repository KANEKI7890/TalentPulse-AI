<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, type FormInstance, type FormRules } from 'element-plus'
import { Lock, User, Ticket } from '@element-plus/icons-vue'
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
  <div class="login-page">
    <div class="login-container">
      <div class="hero-panel">
        <div class="hero-badge">TalentPulse AI</div>
        <h1>企业研发人才画像与<br />员工离职风险预警平台</h1>
        <p class="hero-desc">
          融合 Scikit-learn 多模型风险预测、K-Means 人才状态聚类、What-If
          留人仿真与 DeepSeek 大模型智能决策辅助。
        </p>

        <div class="feature-list">
          <div class="feature-item">
            <span class="dot" />
            <span>三模型对比训练与单人 Top-5 风险归因</span>
          </div>
          <div class="feature-item">
            <span class="dot" />
            <span>交互式调薪 / 减负 What-If 策略沙盘</span>
          </div>
          <div class="feature-item">
            <span class="dot" />
            <span>DeepSeek 流式 1v1 留任面谈方案生成</span>
          </div>
          <div class="feature-item">
            <span class="dot" />
            <span>RBAC 角色权限与员工隐私严格隔离</span>
          </div>
        </div>
      </div>

      <el-card class="auth-card" shadow="always">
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
                  placeholder="请输入用户名（如 admin / emp001）"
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
              <el-form-item>
                <el-button
                  type="primary"
                  :loading="submitting"
                  class="submit-btn"
                  @click="handleLogin"
                >
                  登 录
                </el-button>
              </el-form-item>
            </el-form>

            <el-divider>演示账号快捷填充</el-divider>
            <div class="demo-actions">
              <el-button size="small" plain type="warning" @click="fillDemo('admin')">
                体验主管视角 (admin)
              </el-button>
              <el-button size="small" plain type="success" @click="fillDemo('employee')">
                体验员工视角 (emp001)
              </el-button>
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
                  placeholder="设置用户名（3~32位）"
                  :prefix-icon="User"
                />
              </el-form-item>
              <el-form-item prop="password">
                <el-input
                  v-model="registerForm.password"
                  type="password"
                  show-password
                  placeholder="设置密码（至少6位）"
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
                  placeholder="绑定工号（选填，如 EMP0002）"
                  :prefix-icon="Ticket"
                />
              </el-form-item>
              <el-form-item>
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

        <div class="health-footer">
          <span v-if="healthLoading">正在探测后端服务...</span>
          <template v-else-if="healthInfo">
            <el-tag
              size="small"
              :type="healthInfo.database === 'connected' ? 'success' : 'danger'"
            >
              后端服务在线 · 数据库 {{ healthInfo.database }} · 样本
              {{ healthInfo.employee_count }} 人
            </el-tag>
          </template>
          <template v-else>
            <el-tag size="small" type="danger">
              未检测到后端 API（请启动 8000 端口 FastAPI 服务）
            </el-tag>
          </template>
        </div>
      </el-card>
    </div>
  </div>
</template>

<style scoped>
.login-page {
  min-height: 100vh;
  background: radial-gradient(circle at 15% 20%, #dbeafe 0%, #f4f7fb 45%, #e0f2fe 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
}

.login-container {
  width: 100%;
  max-width: 980px;
  display: grid;
  grid-template-columns: 1.1fr 0.95fr;
  gap: 28px;
  align-items: center;
}

.hero-panel {
  padding: 16px 8px;
}

.hero-badge {
  display: inline-block;
  padding: 6px 14px;
  border-radius: 999px;
  background-color: #0f172a;
  color: #38bdf8;
  font-size: 13px;
  font-weight: 600;
  margin-bottom: 18px;
}

.hero-panel h1 {
  margin: 0 0 14px;
  font-size: 30px;
  line-height: 1.35;
  color: #0f172a;
}

.hero-desc {
  color: #475569;
  font-size: 15px;
  line-height: 1.7;
  margin-bottom: 24px;
}

.feature-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.feature-item {
  display: flex;
  align-items: center;
  gap: 10px;
  color: #1e293b;
  font-size: 14px;
}

.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #2563eb;
  flex-shrink: 0;
}

.auth-card {
  border-radius: 16px;
  border: 1px solid #e2e8f0;
}

.submit-btn {
  width: 100%;
}

.demo-actions {
  display: flex;
  justify-content: space-between;
  gap: 10px;
}

.demo-actions .el-button {
  flex: 1;
}

.health-footer {
  margin-top: 18px;
  text-align: center;
  font-size: 12px;
  color: #64748b;
}

@media (max-width: 820px) {
  .login-container {
    grid-template-columns: 1fr;
  }
}
</style>
