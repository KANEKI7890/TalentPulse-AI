<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, type FormInstance, type FormRules, type UploadFile } from 'element-plus'
import {
  Download,
  FolderAdd,
  Plus,
  Refresh,
  Search,
  Upload,
} from '@element-plus/icons-vue'
import LiquidGlass from '@/components/LiquidGlass.vue'
import {
  createDepartmentApi,
  createEmployeeApi,
  deleteEmployeeApi,
  downloadTemplateCsvApi,
  exportEmployeesCsvApi,
  importEmployeesCsvApi,
  listDepartmentsApi,
  listEmployeesApi,
  updateEmployeeApi,
  type CsvImportResponse,
  type DepartmentOut,
  type EmployeeAdminOut,
  type EmployeeCreate,
  type RiskLevel,
} from '@/api/employees'

const route = useRoute()
const router = useRouter()

const loading = ref(false)
const departments = ref<DepartmentOut[]>([])
const employees = ref<EmployeeAdminOut[]>([])
const total = ref(0)

const filters = reactive<{
  keyword: string
  dept_id: number | undefined
  job_level: string
  risk_level: RiskLevel | ''
  page: number
  page_size: number
}>({
  keyword: '',
  dept_id: undefined,
  job_level: '',
  risk_level: '',
  page: 1,
  page_size: 15,
})

const drawerOpen = ref(false)
const editingId = ref<number | null>(null)
const savingEmployee = ref(false)
const empFormRef = ref<FormInstance>()

const defaultEmpForm = (): EmployeeCreate => ({
  emp_no: '',
  name: '',
  dept_id: departments.value[0]?.id ?? 1,
  job_title: '研发工程师',
  job_level: 'P6',
  age: 28,
  tenure_years: 3.0,
  monthly_hours: 175,
  overtime_hours: 15,
  project_count: 2,
  commit_score: 78,
  last_eval_score: 82,
  satisfaction_level: 0.72,
  monthly_salary: 22,
  years_since_promotion: 1.0,
  unused_leave_days: 4,
  training_times: 2,
  is_left_history: false,
})

const empForm = reactive<EmployeeCreate>(defaultEmpForm())

const empRules: FormRules = {
  emp_no: [{ required: true, message: '请输入工号', trigger: 'blur' }],
  name: [{ required: true, message: '请输入姓名', trigger: 'blur' }],
  dept_id: [{ required: true, message: '请选择部门', trigger: 'change' }],
  job_title: [{ required: true, message: '请输入岗位', trigger: 'blur' }],
  job_level: [{ required: true, message: '请选择职级', trigger: 'change' }],
  overtime_hours: [
    {
      validator: (_rule, value, callback) => {
        if (Number(value) > Number(empForm.monthly_hours)) {
          callback(new Error('月均加班时长不能超过月均总工时'))
        } else {
          callback()
        }
      },
      trigger: 'change',
    },
  ],
}

const deptDialogOpen = ref(false)
const savingDept = ref(false)
const deptFormRef = ref<FormInstance>()
const deptForm = reactive({
  dept_code: '',
  name: '',
  manager_name: '',
  target_headcount: 80,
})
const deptRules: FormRules = {
  dept_code: [{ required: true, message: '请输入部门编码', trigger: 'blur' }],
  name: [{ required: true, message: '请输入部门名称', trigger: 'blur' }],
  manager_name: [{ required: true, message: '请输入负责人姓名', trigger: 'blur' }],
}

const csvDialogOpen = ref(false)
const selectedCsvFile = ref<File | null>(null)
const importingCsv = ref(false)
const csvResult = ref<CsvImportResponse | null>(null)

async function loadDepartments() {
  departments.value = await listDepartmentsApi()
}

async function loadEmployees() {
  loading.value = true
  try {
    const res = await listEmployeesApi({
      keyword: filters.keyword.trim() || undefined,
      dept_id: filters.dept_id,
      job_level: filters.job_level || undefined,
      risk_level: filters.risk_level || undefined,
      page: filters.page,
      page_size: filters.page_size,
    })
    employees.value = res.items
    total.value = res.total
  } finally {
    loading.value = false
  }
}

function handleSearch() {
  filters.page = 1
  loadEmployees()
}

function handleReset() {
  filters.keyword = ''
  filters.dept_id = undefined
  filters.job_level = ''
  filters.risk_level = ''
  filters.page = 1
  loadEmployees()
}

function openCreateDrawer() {
  editingId.value = null
  Object.assign(empForm, defaultEmpForm())
  drawerOpen.value = true
}

function openEditDrawer(row: EmployeeAdminOut) {
  editingId.value = row.id
  Object.assign(empForm, {
    emp_no: row.emp_no,
    name: row.name,
    dept_id: row.dept_id,
    job_title: row.job_title,
    job_level: row.job_level,
    age: row.age,
    tenure_years: row.tenure_years,
    monthly_hours: row.monthly_hours,
    overtime_hours: row.overtime_hours,
    project_count: row.project_count,
    commit_score: row.commit_score,
    last_eval_score: row.last_eval_score,
    satisfaction_level: row.satisfaction_level,
    monthly_salary: row.monthly_salary,
    years_since_promotion: row.years_since_promotion,
    unused_leave_days: row.unused_leave_days,
    training_times: row.training_times,
    is_left_history: row.is_left_history,
  })
  drawerOpen.value = true
}

async function submitEmployee() {
  const valid = await empFormRef.value?.validate().catch(() => false)
  if (!valid) return

  savingEmployee.value = true
  try {
    if (editingId.value === null) {
      await createEmployeeApi({ ...empForm })
      ElMessage.success('员工档案已创建')
    } else {
      await updateEmployeeApi(editingId.value, { ...empForm })
      ElMessage.success('员工档案已更新')
    }
    drawerOpen.value = false
    await Promise.all([loadEmployees(), loadDepartments()])
  } finally {
    savingEmployee.value = false
  }
}

async function handleDelete(row: EmployeeAdminOut) {
  await deleteEmployeeApi(row.id)
  ElMessage.success(`已删除 ${row.name} (${row.emp_no})`)
  await Promise.all([loadEmployees(), loadDepartments()])
}

async function submitDepartment() {
  const valid = await deptFormRef.value?.validate().catch(() => false)
  if (!valid) return

  savingDept.value = true
  try {
    await createDepartmentApi({ ...deptForm })
    ElMessage.success('新部门已创建')
    deptDialogOpen.value = false
    deptForm.dept_code = ''
    deptForm.name = ''
    deptForm.manager_name = ''
    await loadDepartments()
  } finally {
    savingDept.value = false
  }
}

function openCsvDialog() {
  selectedCsvFile.value = null
  csvResult.value = null
  csvDialogOpen.value = true
}

function handleCsvSelect(uploadFile: UploadFile) {
  selectedCsvFile.value = uploadFile.raw ?? null
  csvResult.value = null
}

async function handleCsvUpload() {
  if (!selectedCsvFile.value) {
    ElMessage.warning('请先选择一个 .csv 文件')
    return
  }
  importingCsv.value = true
  try {
    csvResult.value = await importEmployeesCsvApi(selectedCsvFile.value)
    ElMessage.success(
      `导入完成：新增 ${csvResult.value.inserted} 条，更新 ${csvResult.value.updated} 条`,
    )
    await Promise.all([loadEmployees(), loadDepartments()])
  } finally {
    importingCsv.value = false
  }
}

async function handleExport() {
  await exportEmployeesCsvApi({
    keyword: filters.keyword.trim() || undefined,
    dept_id: filters.dept_id,
    job_level: filters.job_level || undefined,
    risk_level: filters.risk_level || undefined,
  })
  ElMessage.success('已导出 CSV 文件')
}

function riskClass(level?: RiskLevel | null): string {
  if (level === 'HIGH') return 'is-high'
  if (level === 'MEDIUM') return 'is-medium'
  if (level === 'LOW') return 'is-low'
  return 'is-none'
}

onMounted(async () => {
  const qDept = Number(route.query.deptId)
  if (Number.isInteger(qDept) && qDept > 0) {
    filters.dept_id = qDept
  }
  await Promise.all([loadDepartments(), loadEmployees()])
})
</script>

<template>
  <div class="employees-wrap">
    <div class="horizon-bar">
      <div>
        <h1 class="page-heading">研发人才档案库</h1>
        <p class="page-desc">全维度研发效能特征维护、CSV 批量导入清洗与部门编制管理</p>
      </div>
      <div class="action-btns">
        <el-button :icon="FolderAdd" @click="deptDialogOpen = true">新增部门</el-button>
        <el-button :icon="Download" @click="downloadTemplateCsvApi">模板</el-button>
        <el-button :icon="Upload" @click="openCsvDialog">批量导入</el-button>
        <el-button :icon="Download" @click="handleExport">导出 CSV</el-button>
        <el-button type="primary" :icon="Plus" @click="openCreateDrawer">新增员工</el-button>
      </div>
    </div>

    <LiquidGlass
      :radius="22"
      :bevel-depth="12"
      :scale="26"
      :aberration="1.6"
      :frost="12"
      :tint="0.56"
    >
      <div class="filter-bar">
        <div class="filter-inputs">
          <el-input
            v-model="filters.keyword"
            placeholder="搜索姓名或工号 (如 EMP0001)"
            clearable
            style="width: 230px"
            :prefix-icon="Search"
            @keyup.enter="handleSearch"
          />
          <el-select
            v-model="filters.dept_id"
            placeholder="全部部门"
            clearable
            style="width: 165px"
            @change="handleSearch"
          >
            <el-option
              v-for="d in departments"
              :key="d.id"
              :label="`${d.name} (${d.employee_count})`"
              :value="d.id"
            />
          </el-select>
          <el-select
            v-model="filters.job_level"
            placeholder="职级"
            clearable
            style="width: 110px"
            @change="handleSearch"
          >
            <el-option v-for="lv in ['P5', 'P6', 'P7', 'P8']" :key="lv" :label="lv" :value="lv" />
          </el-select>
          <el-select
            v-model="filters.risk_level"
            placeholder="风险等级"
            clearable
            style="width: 130px"
            @change="handleSearch"
          >
            <el-option label="高风险 HIGH" value="HIGH" />
            <el-option label="中风险 MEDIUM" value="MEDIUM" />
            <el-option label="低风险 LOW" value="LOW" />
          </el-select>
        </div>

        <div class="filter-actions">
          <el-button type="primary" @click="handleSearch">筛选</el-button>
          <el-button :icon="Refresh" @click="handleReset">重置</el-button>
        </div>
      </div>
    </LiquidGlass>

    <section class="cirrus-sheet table-sheet">
      <el-table v-loading="loading" :data="employees" style="width: 100%">
        <el-table-column prop="emp_no" label="工号" width="110">
          <template #default="{ row }">
            <span class="tp-mono" style="font-size: 12.5px; color: var(--cirrus-sky)">
              {{ row.emp_no }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="name" label="姓名" width="96">
          <template #default="{ row }">
            <span style="font-weight: 500; color: var(--cirrus-obsidian)">{{ row.name }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="dept_name" label="研发部门" min-width="120" />
        <el-table-column label="岗位 / 职级" min-width="175">
          <template #default="{ row }">
            <span>{{ row.job_title }}</span>
            <span class="level-capsule tp-mono">{{ row.job_level }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="overtime_hours" label="月加班(h)" width="96" align="right">
          <template #default="{ row }">{{ row.overtime_hours.toFixed(1) }}</template>
        </el-table-column>
        <el-table-column prop="satisfaction_level" label="满意度" width="88" align="right">
          <template #default="{ row }">{{ row.satisfaction_level.toFixed(3) }}</template>
        </el-table-column>
        <el-table-column prop="monthly_salary" label="月薪(k)" width="88" align="right">
          <template #default="{ row }">{{ row.monthly_salary.toFixed(1) }}</template>
        </el-table-column>
        <el-table-column label="预测风险" width="138">
          <template #default="{ row }">
            <span class="tp-risk-pill" :class="riskClass(row.latest_prediction?.risk_level)">
              <template v-if="row.latest_prediction">
                {{ row.latest_prediction.risk_level }}
                {{ (row.latest_prediction.risk_probability * 100).toFixed(1) }}%
              </template>
              <template v-else>待预测</template>
            </span>
          </template>
        </el-table-column>
        <el-table-column label="人才画像" min-width="140">
          <template #default="{ row }">
            <span v-if="row.latest_prediction" class="cluster-pill">
              {{ row.latest_prediction.cluster_label }}
            </span>
            <span v-else style="color: var(--cirrus-ink-muted); font-size: 12px">—</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="86" align="center">
          <template #default="{ row }">
            <span class="state-pill" :class="row.is_left_history ? 'is-left' : 'is-active'">
              {{ row.is_left_history ? '历史离职' : '在职' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button
              link
              type="primary"
              size="small"
              style="color: var(--cirrus-sky)"
              @click="router.push({ path: '/risk-center', query: { empId: String(row.id) } })"
            >
              仿真
            </el-button>
            <el-button link type="primary" size="small" @click="openEditDrawer(row)">
              编辑
            </el-button>
            <el-popconfirm
              :title="`确认删除员工 ${row.name} (${row.emp_no}) 吗？`"
              @confirm="handleDelete(row)"
            >
              <template #reference>
                <el-button link type="danger" size="small">删除</el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-row">
        <el-pagination
          v-model:current-page="filters.page"
          v-model:page-size="filters.page_size"
          :page-sizes="[15, 30, 50]"
          layout="total, sizes, prev, pager, next"
          :total="total"
          @current-change="loadEmployees"
          @size-change="handleSearch"
        />
      </div>
    </section>

    <el-drawer
      v-model="drawerOpen"
      :title="editingId === null ? '新增研发员工档案' : '编辑员工档案'"
      size="540px"
    >
      <el-form ref="empFormRef" :model="empForm" :rules="empRules" label-position="top">
        <el-row :gutter="14">
          <el-col :span="12">
            <el-form-item label="工号" prop="emp_no">
              <el-input v-model="empForm.emp_no" placeholder="如 EMP0501" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="姓名" prop="name">
              <el-input v-model="empForm.name" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="所属部门" prop="dept_id">
              <el-select v-model="empForm.dept_id" style="width: 100%">
                <el-option v-for="d in departments" :key="d.id" :label="d.name" :value="d.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="岗位名称" prop="job_title">
              <el-input v-model="empForm.job_title" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="职级" prop="job_level">
              <el-select v-model="empForm.job_level" style="width: 100%">
                <el-option v-for="lv in ['P5', 'P6', 'P7', 'P8']" :key="lv" :label="lv" :value="lv" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="年龄">
              <el-input-number v-model="empForm.age" :min="18" :max="70" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="司龄 (年)">
              <el-input-number v-model="empForm.tenure_years" :min="0" :max="40" :step="0.5" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="月均总工时 (h)">
              <el-input-number v-model="empForm.monthly_hours" :min="40" :max="360" :step="2" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="月均加班 (h)" prop="overtime_hours">
              <el-input-number v-model="empForm.overtime_hours" :min="0" :max="200" :step="2" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="并行项目数">
              <el-input-number v-model="empForm.project_count" :min="0" :max="12" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="代码活跃度 (0-100)">
              <el-input-number v-model="empForm.commit_score" :min="0" :max="100" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="绩效评分 (0-100)">
              <el-input-number v-model="empForm.last_eval_score" :min="0" :max="100" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="满意度 (0-1)">
              <el-input-number
                v-model="empForm.satisfaction_level"
                :min="0"
                :max="1"
                :step="0.05"
                :precision="3"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="月薪 (千元)">
              <el-input-number v-model="empForm.monthly_salary" :min="3" :max="200" :step="1" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="未晋升年数">
              <el-input-number
                v-model="empForm.years_since_promotion"
                :min="0"
                :max="20"
                :step="0.5"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="未休年假 (天)">
              <el-input-number v-model="empForm.unused_leave_days" :min="0" :max="60" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="年度培训 (次)">
              <el-input-number v-model="empForm.training_times" :min="0" :max="30" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="历史离职标记">
              <el-switch
                v-model="empForm.is_left_history"
                active-text="已离职"
                inactive-text="在职"
              />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <el-button @click="drawerOpen = false">取消</el-button>
        <el-button type="primary" :loading="savingEmployee" @click="submitEmployee">保存档案</el-button>
      </template>
    </el-drawer>

    <el-dialog v-model="deptDialogOpen" title="新增研发部门" width="440px">
      <el-form ref="deptFormRef" :model="deptForm" :rules="deptRules" label-position="top">
        <el-form-item label="部门编码" prop="dept_code">
          <el-input v-model="deptForm.dept_code" placeholder="如 DATA_ENG" />
        </el-form-item>
        <el-form-item label="部门名称" prop="name">
          <el-input v-model="deptForm.name" placeholder="如 数据平台部" />
        </el-form-item>
        <el-form-item label="部门负责人" prop="manager_name">
          <el-input v-model="deptForm.manager_name" />
        </el-form-item>
        <el-form-item label="目标编制人数">
          <el-input-number v-model="deptForm.target_headcount" :min="0" :max="1000" style="width: 100%" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="deptDialogOpen = false">取消</el-button>
        <el-button type="primary" :loading="savingDept" @click="submitDepartment">创建部门</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="csvDialogOpen" title="批量导入研发员工 CSV" width="580px">
      <el-upload
        drag
        :auto-upload="false"
        accept=".csv"
        :limit="1"
        :on-change="handleCsvSelect"
      >
        <el-icon class="el-icon--upload"><Upload /></el-icon>
        <div class="el-upload__text">将 UTF-8 或 GBK 编码的 CSV 拖到此处，或 <em>点击选择</em></div>
        <template #tip>
          <div class="el-upload__tip">
            支持新增或按 emp_no 局部更新（单文件不超过 5MB，建议先下载标准模板）
          </div>
        </template>
      </el-upload>

      <div v-if="csvResult" class="csv-summary">
        <div class="csv-stats tp-num">
          <span>总行数：<strong>{{ csvResult.total_rows }}</strong></span>
          <span style="color: var(--cirrus-meadow)">新增：<strong>{{ csvResult.inserted }}</strong></span>
          <span style="color: var(--cirrus-sky)">更新：<strong>{{ csvResult.updated }}</strong></span>
          <span style="color: var(--cirrus-rose)">失败：<strong>{{ csvResult.failed }}</strong></span>
        </div>
        <el-table
          v-if="csvResult.errors.length"
          :data="csvResult.errors"
          size="small"
          max-height="200"
          style="margin-top: 10px"
        >
          <el-table-column prop="row" label="CSV 行号" width="90" />
          <el-table-column prop="message" label="校验/写入错误原因" />
        </el-table>
      </div>

      <template #footer>
        <el-button @click="csvDialogOpen = false">关闭</el-button>
        <el-button type="primary" :loading="importingCsv" @click="handleCsvUpload">
          开始导入
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.employees-wrap {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.horizon-bar {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;
  padding: 6px 4px 2px;
}

.page-heading {
  margin: 0;
  font-size: 24px;
  font-weight: 500;
  letter-spacing: -0.025em;
  color: var(--cirrus-obsidian);
}

.page-desc {
  margin: 4px 0 0;
  font-size: 13.5px;
  color: var(--cirrus-ink-secondary);
}

.action-btns,
.filter-inputs,
.filter-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}

.filter-bar {
  padding: 14px 18px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 10px;
}

.table-sheet {
  overflow: hidden;
  padding: 4px 6px 0;
}

.level-capsule {
  display: inline-block;
  margin-left: 7px;
  padding: 1px 8px;
  border-radius: 999px;
  font-size: 11px;
  background: rgba(241, 245, 249, 0.9);
  color: var(--cirrus-ink-secondary);
}

.cluster-pill {
  display: inline-block;
  padding: 2px 9px;
  border-radius: 999px;
  font-size: 12px;
  background: var(--cirrus-sky-soft);
  color: #0369a1;
}

.state-pill {
  display: inline-block;
  padding: 2px 9px;
  border-radius: 999px;
  font-size: 11.5px;
}
.state-pill.is-active {
  background: var(--cirrus-meadow-soft);
  color: var(--cirrus-meadow);
}
.state-pill.is-left {
  background: rgba(241, 245, 249, 0.9);
  color: var(--cirrus-ink-muted);
}

.pagination-row {
  padding: 14px 20px;
  display: flex;
  justify-content: flex-end;
  border-top: 1px solid var(--cirrus-hairline);
}

.csv-summary {
  margin-top: 16px;
  padding-top: 14px;
  border-top: 1px solid var(--cirrus-hairline);
}

.csv-stats {
  display: flex;
  gap: 18px;
  font-size: 13px;
}
</style>
