from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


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
