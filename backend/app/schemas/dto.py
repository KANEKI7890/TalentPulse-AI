from datetime import datetime
from typing import Annotated, Literal, Optional

from pydantic import (
    AliasChoices,
    AliasPath,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
)


class HealthResponse(BaseModel):
    """健康检查接口返回的服务、数据库和模型状态。"""

    model_config = ConfigDict(from_attributes=True)

    status: str
    database: str
    ml_model_ready: bool
    employee_count: int


class LoginRequest(BaseModel):
    """登录请求。先校验字段非空，再由认证逻辑校验账号和密码。"""

    username: str = Field(min_length=1)
    password: str = Field(min_length=1)


class RegisterRequest(BaseModel):
    """注册请求。提交 emp_no 时，由注册逻辑查找并绑定员工档案。"""

    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=6)

    # Optional 允许传入 null，默认值 None 允许省略该字段。
    emp_no: Optional[str] = None


class EmployeeBrief(BaseModel):
    """用户信息中嵌套的员工摘要，可从 EmployeeProfile 对象读取属性。"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    emp_no: str
    name: str
    dept_id: int
    job_title: str
    job_level: str


class UserInfoResponse(BaseModel):
    """登录和当前用户接口共用的公开用户信息。"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    role: str

    # employee_id 是固定响应字段。账号未绑定员工时，值为 null。
    employee_id: Optional[int]
    is_active: bool

    # 已绑定时，Pydantic 会把关联的 ORM 对象转换成 EmployeeBrief。
    employee: Optional[EmployeeBrief] = None


class TokenResponse(BaseModel):
    """登录成功后返回令牌和当前用户信息。"""

    model_config = ConfigDict(from_attributes=True)

    access_token: str
    token_type: str = "bearer"
    user: UserInfoResponse


Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)]
Code = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=32)]
JobLevel = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=16)]
RecordId = Annotated[int, Field(gt=0, le=2**63 - 1)]
Count = Annotated[int, Field(ge=0, le=2**31 - 1)]
Age = Annotated[int, Field(ge=18, le=70)]
Years = Annotated[float, Field(ge=0, le=999.9)]
MonthlyHours = Annotated[float, Field(ge=0.1, le=9999.9)]
OvertimeHours = Annotated[float, Field(ge=0, le=9999.9)]
Score = Annotated[float, Field(ge=0, le=100)]
Satisfaction = Annotated[float, Field(ge=0, le=1)]
Salary = Annotated[float, Field(ge=0, le=9999.99)]


class DepartmentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dept_code: Code
    name: Name
    manager_name: Name
    target_headcount: Count = 0


class DepartmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    dept_code: str
    name: str
    manager_name: str
    target_headcount: int
    created_at: datetime
    employee_count: int = Field(default=0, description="在职员工人数")


class EmployeeCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    emp_no: Code
    name: Name
    dept_id: RecordId
    job_title: Name
    job_level: JobLevel
    age: Age
    tenure_years: Years
    monthly_hours: MonthlyHours
    overtime_hours: OvertimeHours
    project_count: Count = 1
    commit_score: Score
    last_eval_score: Score
    satisfaction_level: Satisfaction
    monthly_salary: Salary
    years_since_promotion: Years = 0
    unused_leave_days: Count = 0
    training_times: Count = 0
    is_left_history: bool = False


class EmployeeUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    emp_no: Optional[Code] = None
    name: Optional[Name] = None
    dept_id: Optional[RecordId] = None
    job_title: Optional[Name] = None
    job_level: Optional[JobLevel] = None
    age: Optional[Age] = None
    tenure_years: Optional[Years] = None
    monthly_hours: Optional[MonthlyHours] = None
    overtime_hours: Optional[OvertimeHours] = None
    project_count: Optional[Count] = None
    commit_score: Optional[Score] = None
    last_eval_score: Optional[Score] = None
    satisfaction_level: Optional[Satisfaction] = None
    monthly_salary: Optional[Salary] = None
    years_since_promotion: Optional[Years] = None
    unused_leave_days: Optional[Count] = None
    training_times: Optional[Count] = None
    is_left_history: Optional[bool] = None

    @field_validator("*")
    @classmethod
    def reject_explicit_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("局部更新请省略不修改的字段，员工字段不能为 null")
        return value


class EmployeeSelfOut(EmployeeBrief):
    """Allowlisted response for an employee viewing their own profile."""

    dept_name: str = Field(validation_alias=AliasChoices("dept_name", AliasPath("department", "name")))
    age: int
    tenure_years: float
    monthly_hours: float
    overtime_hours: float
    project_count: int
    commit_score: float
    last_eval_score: float
    satisfaction_level: float
    monthly_salary: float
    years_since_promotion: float
    unused_leave_days: int
    training_times: int


class EmployeePredictionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    risk_probability: float
    risk_level: str
    cluster_label: str


class EmployeeAdminOut(EmployeeSelfOut):
    is_left_history: bool
    created_at: datetime
    updated_at: datetime
    latest_prediction: Optional[EmployeePredictionOut] = None


class PaginatedEmployeesResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[EmployeeAdminOut]


class CsvImportError(BaseModel):
    row: int = Field(description="CSV 行号，表头为第 1 行")
    message: str


class CsvImportResponse(BaseModel):
    total_rows: int
    inserted: int
    updated: int
    failed: int
    errors: list[CsvImportError]


RiskLevel = Literal["LOW", "MEDIUM", "HIGH"]
Probability = Annotated[float, Field(ge=0, le=1)]


class FeatureImportanceOut(BaseModel):
    feature: str
    label: str
    importance: float


class MlModelRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    run_tag: str
    algorithm_name: str
    train_samples: int
    test_samples: int
    accuracy: float
    precision_score: float
    recall_score: float
    f1_score: float
    roc_auc: float
    silhouette_score: float
    feature_importances: list[FeatureImportanceOut] = Field(
        validation_alias=AliasChoices("feature_importances", "feature_importances_json"),
    )
    confusion_matrix: list[list[int]] = Field(
        validation_alias=AliasChoices("confusion_matrix", "confusion_matrix_json"),
    )
    model_path: str
    is_active: bool
    created_by: int | None
    created_at: datetime


class MlTrainResponse(BaseModel):
    run_tag: str
    active_run_id: int
    predictions_refreshed: int
    runs: list[MlModelRunOut]


class MlActivateResponse(BaseModel):
    active_run: MlModelRunOut
    predictions_refreshed: int


class RiskFactorOut(BaseModel):
    feature: str
    label: str
    value: float
    baseline: float
    impact: Probability = Field(description="此因子占所有正向风险贡献的比例")
    direction: Literal["risk_up"] = "risk_up"
    description: str


class PredictionDetailOut(EmployeePredictionOut):
    employee_id: int
    model_run_id: int
    risk_probability: Probability
    risk_level: RiskLevel
    cluster_id: int
    pca_x: float
    pca_y: float
    top_factors: list[RiskFactorOut] = Field(
        validation_alias=AliasChoices("top_factors", "top_factors_json"),
    )
    predicted_at: datetime


class WhatIfParameters(BaseModel):
    model_config = ConfigDict(extra="forbid")

    salary_delta_pct: float = Field(default=0, ge=-10, le=30)
    overtime_delta_hours: float = Field(default=0, ge=-40, le=10)
    project_delta: int = Field(default=0, ge=-3, le=2)
    promotion_reset: bool = False
    satisfaction_boost: float = Field(default=0, ge=0, le=.25)


class WhatIfRequest(WhatIfParameters):
    employee_id: RecordId


class WhatIfResponse(BaseModel):
    employee_id: int
    model_run_id: int
    original_probability: Probability
    adjusted_probability: Probability
    original_risk_level: RiskLevel
    adjusted_risk_level: RiskLevel
    risk_reduction: float = Field(description="原始概率减去干预后概率")
    risk_level_changed: bool


AiSceneType = Literal["RETENTION_PLAN", "GROWTH_ADVICE", "QA_CHAT"]
ChatText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class AiRetentionWhatIf(WhatIfParameters):
    employee_id: RecordId | None = None


class AiRetentionRequest(BaseModel):
    what_if: AiRetentionWhatIf | None = None
    notes: ChatText | None = None


class AiChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: ChatText


class AiChatRequest(BaseModel):
    question: ChatText
    history: list[AiChatMessage] = Field(default_factory=list, max_length=20)
    employee_id: RecordId | None = None


class AiAdviceLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int | None
    user_id: int
    scene_type: AiSceneType
    response_markdown: str
    model_name: str
    token_usage: int
    latency_ms: int
    created_at: datetime
    is_fallback: bool = False


class DashboardActiveModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    algorithm_name: str
    roc_auc: float
    silhouette_score: float


class DashboardKpis(BaseModel):
    total_employees: int
    active_employees: int
    predicted_employees: int
    high_risk_count: int
    medium_risk_count: int
    average_risk_probability: float | None
    active_model: DashboardActiveModel | None


class DepartmentRiskStats(BaseModel):
    dept_id: int
    dept_code: str
    dept_name: str
    total_employees: int
    active_employees: int
    low: int
    medium: int
    high: int
    average_risk_probability: float | None
    average_overtime_hours: float | None


class ClusterFeatureMeans(BaseModel):
    monthly_hours: float
    overtime_hours: float
    last_eval_score: float
    satisfaction_level: float
    commit_score: float
    years_since_promotion: float


class DashboardClusterStats(BaseModel):
    cluster_id: int
    cluster_label: str
    employee_count: int
    feature_means: ClusterFeatureMeans


class DashboardPcaPoint(BaseModel):
    employee_id: int
    emp_no: str
    name: str
    dept_name: str
    pca_x: float
    pca_y: float
    cluster_label: str
    risk_level: RiskLevel
    risk_probability: Probability


class DashboardOvertimePoint(BaseModel):
    employee_id: int
    name: str
    overtime_hours: float
    satisfaction_level: float
    risk_level: RiskLevel | None


class DashboardOverviewOut(BaseModel):
    kpis: DashboardKpis
    dept_risk_stats: list[DepartmentRiskStats]
    cluster_stats: list[DashboardClusterStats]
    pca_points: list[DashboardPcaPoint]
    overtime_satisfaction_points: list[DashboardOvertimePoint]
    feature_importances: list[FeatureImportanceOut]


class PersonalRadarMetric(BaseModel):
    key: str
    label: str
    unit: str
    personal_value: float
    department_average: float | None
    max_value: float


class DashboardPersonalOut(BaseModel):
    employee: EmployeeBrief
    dept_name: str
    radar_metrics: list[PersonalRadarMetric]
    status_hint: str
