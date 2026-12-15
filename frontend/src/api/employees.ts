import request from './request'

export type RiskLevel = 'LOW' | 'MEDIUM' | 'HIGH'

export interface DepartmentOut {
  id: number
  dept_code: string
  name: string
  manager_name: string
  target_headcount: number
  created_at: string
  employee_count: number
}

export interface DepartmentCreate {
  dept_code: string
  name: string
  manager_name: string
  target_headcount: number
}

export interface EmployeePredictionOut {
  risk_probability: number
  risk_level: RiskLevel
  cluster_label: string
}

export interface EmployeeAdminOut {
  id: number
  emp_no: string
  name: string
  dept_id: number
  job_title: string
  job_level: string
  dept_name: string
  age: number
  tenure_years: number
  monthly_hours: number
  overtime_hours: number
  project_count: number
  commit_score: number
  last_eval_score: number
  satisfaction_level: number
  monthly_salary: number
  years_since_promotion: number
  unused_leave_days: number
  training_times: number
  is_left_history: boolean
  created_at: string
  updated_at: string
  latest_prediction: EmployeePredictionOut | null
}

export interface EmployeeCreate {
  emp_no: string
  name: string
  dept_id: number
  job_title: string
  job_level: string
  age: number
  tenure_years: number
  monthly_hours: number
  overtime_hours: number
  project_count: number
  commit_score: number
  last_eval_score: number
  satisfaction_level: number
  monthly_salary: number
  years_since_promotion: number
  unused_leave_days: number
  training_times: number
  is_left_history: boolean
}

export type EmployeeUpdate = Partial<EmployeeCreate>

export interface EmployeeListParams {
  keyword?: string
  dept_id?: number
  job_level?: string
  risk_level?: RiskLevel
  page?: number
  page_size?: number
}

export interface PaginatedEmployeesResponse {
  total: number
  page: number
  page_size: number
  items: EmployeeAdminOut[]
}

export interface CsvImportError {
  row: number
  message: string
}

export interface CsvImportResponse {
  total_rows: number
  inserted: number
  updated: number
  failed: number
  errors: CsvImportError[]
}

export async function listDepartmentsApi(): Promise<DepartmentOut[]> {
  const { data } = await request.get<DepartmentOut[]>('/departments')
  return data
}

export async function createDepartmentApi(payload: DepartmentCreate): Promise<DepartmentOut> {
  const { data } = await request.post<DepartmentOut>('/departments', payload)
  return data
}

export async function listEmployeesApi(
  params: EmployeeListParams,
): Promise<PaginatedEmployeesResponse> {
  const { data } = await request.get<PaginatedEmployeesResponse>('/employees', { params })
  return data
}

export async function getEmployeeDetailApi(employeeId: number): Promise<EmployeeAdminOut> {
  const { data } = await request.get<EmployeeAdminOut>(`/employees/${employeeId}`)
  return data
}

export async function createEmployeeApi(payload: EmployeeCreate): Promise<EmployeeAdminOut> {
  const { data } = await request.post<EmployeeAdminOut>('/employees', payload)
  return data
}

export async function updateEmployeeApi(
  employeeId: number,
  payload: EmployeeUpdate,
): Promise<EmployeeAdminOut> {
  const { data } = await request.put<EmployeeAdminOut>(`/employees/${employeeId}`, payload)
  return data
}

export async function deleteEmployeeApi(employeeId: number): Promise<void> {
  await request.delete(`/employees/${employeeId}`)
}

function triggerBlobDownload(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
}

export async function downloadTemplateCsvApi(): Promise<void> {
  const { data } = await request.get<Blob>('/employees/template-csv', {
    responseType: 'blob',
  })
  triggerBlobDownload(data, 'employees_template.csv')
}

export async function exportEmployeesCsvApi(
  params: Omit<EmployeeListParams, 'page' | 'page_size'>,
): Promise<void> {
  const { data } = await request.get<Blob>('/employees/export-csv', {
    params,
    responseType: 'blob',
  })
  triggerBlobDownload(data, 'employees_export.csv')
}

export async function importEmployeesCsvApi(file: File): Promise<CsvImportResponse> {
  const formData = new FormData()
  formData.append('file', file)
  const { data } = await request.post<CsvImportResponse>('/employees/import-csv', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}
