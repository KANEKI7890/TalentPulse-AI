import request from './request'
import type { EmployeeBrief } from './auth'
import type { RiskLevel } from './employees'
import type { FeatureImportanceOut } from './ml'

export interface DashboardActiveModel {
  id: number
  algorithm_name: string
  roc_auc: number
  silhouette_score: number
}

export interface DashboardKpis {
  total_employees: number
  active_employees: number
  predicted_employees: number
  high_risk_count: number
  medium_risk_count: number
  average_risk_probability: number | null
  active_model: DashboardActiveModel | null
}

export interface DepartmentRiskStats {
  dept_id: number
  dept_code: string
  dept_name: string
  total_employees: number
  active_employees: number
  low: number
  medium: number
  high: number
  average_risk_probability: number | null
  average_overtime_hours: number | null
}

export interface ClusterFeatureMeans {
  monthly_hours: number
  overtime_hours: number
  last_eval_score: number
  satisfaction_level: number
  commit_score: number
  years_since_promotion: number
}

export interface DashboardClusterStats {
  cluster_id: number
  cluster_label: string
  employee_count: number
  feature_means: ClusterFeatureMeans
}

export interface DashboardPcaPoint {
  employee_id: number
  emp_no: string
  name: string
  dept_name: string
  pca_x: number
  pca_y: number
  cluster_label: string
  risk_level: RiskLevel
  risk_probability: number
}

export interface DashboardOvertimePoint {
  employee_id: number
  name: string
  overtime_hours: number
  satisfaction_level: number
  risk_level: RiskLevel | null
}

export interface DashboardOverviewOut {
  kpis: DashboardKpis
  dept_risk_stats: DepartmentRiskStats[]
  cluster_stats: DashboardClusterStats[]
  pca_points: DashboardPcaPoint[]
  overtime_satisfaction_points: DashboardOvertimePoint[]
  feature_importances: FeatureImportanceOut[]
}

export interface PersonalRadarMetric {
  key: string
  label: string
  unit: string
  personal_value: number
  department_average: number | null
  max_value: number
}

export interface DashboardPersonalOut {
  employee: EmployeeBrief
  dept_name: string
  radar_metrics: PersonalRadarMetric[]
  status_hint: string
}

export async function fetchDashboardOverviewApi(): Promise<DashboardOverviewOut> {
  const { data } = await request.get<DashboardOverviewOut>('/dashboard/overview')
  return data
}

export async function fetchPersonalDashboardApi(): Promise<DashboardPersonalOut> {
  const { data } = await request.get<DashboardPersonalOut>('/dashboard/personal')
  return data
}
