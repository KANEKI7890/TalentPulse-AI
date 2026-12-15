import request from './request'
import type { RiskLevel } from './employees'

export interface FeatureImportanceOut {
  feature: string
  label: string
  importance: number
}

export interface MlModelRunOut {
  id: number
  run_tag: string
  algorithm_name: string
  train_samples: number
  test_samples: number
  accuracy: number
  precision_score: number
  recall_score: number
  f1_score: number
  roc_auc: number
  silhouette_score: number
  feature_importances: FeatureImportanceOut[]
  confusion_matrix: number[][]
  model_path: string
  is_active: boolean
  created_by: number | null
  created_at: string
}

export interface MlTrainResponse {
  run_tag: string
  active_run_id: number
  predictions_refreshed: number
  runs: MlModelRunOut[]
}

export interface MlActivateResponse {
  active_run: MlModelRunOut
  predictions_refreshed: number
}

export interface RiskFactorOut {
  feature: string
  label: string
  value: number
  baseline: number
  impact: number
  direction: 'risk_up'
  description: string
}

export interface PredictionDetailOut {
  employee_id: number
  model_run_id: number
  risk_probability: number
  risk_level: RiskLevel
  cluster_id: number
  cluster_label: string
  pca_x: number
  pca_y: number
  top_factors: RiskFactorOut[]
  predicted_at: string
}

export interface WhatIfRequest {
  employee_id: number
  salary_delta_pct: number
  overtime_delta_hours: number
  project_delta: number
  promotion_reset: boolean
  satisfaction_boost: number
}

export interface WhatIfResponse {
  employee_id: number
  model_run_id: number
  original_probability: number
  adjusted_probability: number
  original_risk_level: RiskLevel
  adjusted_risk_level: RiskLevel
  risk_reduction: number
  risk_level_changed: boolean
}

export async function trainModelsApi(): Promise<MlTrainResponse> {
  const { data } = await request.post<MlTrainResponse>('/ml/train', null, {
    timeout: 60000,
  })
  return data
}

export async function listModelRunsApi(): Promise<MlModelRunOut[]> {
  const { data } = await request.get<MlModelRunOut[]>('/ml/runs')
  return data
}

export async function activateModelRunApi(runId: number): Promise<MlActivateResponse> {
  const { data } = await request.post<MlActivateResponse>(`/ml/runs/${runId}/activate`, null, {
    timeout: 30000,
  })
  return data
}

export async function predictEmployeeApi(employeeId: number): Promise<PredictionDetailOut> {
  const { data } = await request.post<PredictionDetailOut>(`/ml/predict/${employeeId}`)
  return data
}

export async function simulateWhatIfApi(payload: WhatIfRequest): Promise<WhatIfResponse> {
  const { data } = await request.post<WhatIfResponse>('/ml/what-if', payload)
  return data
}
