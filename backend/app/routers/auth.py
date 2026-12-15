from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.models.entities import EmployeeProfile, SysUser
from app.schemas.dto import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserInfoResponse,
)


router = APIRouter(prefix="/api/auth", tags=["认证与权限"])
DbSession = Annotated[Session, Depends(get_db)]

# 用户名不存在时也执行一次 bcrypt 校验，减少响应耗时差异。
_DUMMY_PASSWORD_HASH = hash_password("talent-pulse-login-placeholder")


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: DbSession) -> TokenResponse:
    user = db.scalar(select(SysUser).where(SysUser.username == payload.username))

    password_hash = user.password_hash if user is not None else _DUMMY_PASSWORD_HASH
    password_valid = verify_password(payload.password, password_hash)

    # 用户名不存在和密码错误使用相同的状态码、提示和响应头。
    if user is None or not password_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 密码通过后再检查账号状态。
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="账号已停用",
        )

    return TokenResponse(
        access_token=create_access_token(user.id),
        user=UserInfoResponse.model_validate(user),
    )


@router.post(
    "/register",
    response_model=UserInfoResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(payload: RegisterRequest, db: DbSession) -> UserInfoResponse:
    # bcrypt 计算放在事务前，缩短员工档案被锁定的时间。
    try:
        password_hash = hash_password(payload.password)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="密码的 UTF-8 编码不能超过 72 字节",
        ) from exc

    try:
        # 正常退出时提交事务，任何异常都会触发回滚。
        with db.begin():
            employee = None
            if payload.emp_no is not None:
                # 先锁员工档案，再开始普通查询。同一工号的并发注册
                # 会等待上一笔事务结束，再检查该工号是否已绑定。
                employee = db.scalar(
                    select(EmployeeProfile)
                    .where(EmployeeProfile.emp_no == payload.emp_no)
                    .with_for_update()
                )

            existing_user_id = db.scalar(
                select(SysUser.id).where(SysUser.username == payload.username)
            )
            if existing_user_id is not None:
                raise HTTPException(status_code=400, detail="用户名已存在")

            if payload.emp_no is not None and employee is None:
                raise HTTPException(status_code=400, detail="员工工号不存在")

            if employee is not None:
                bound_user_id = db.scalar(
                    select(SysUser.id)
                    .where(SysUser.employee_id == employee.id)
                    .limit(1)
                )
                if bound_user_id is not None:
                    raise HTTPException(status_code=400, detail="员工工号已绑定")

            user = SysUser(
                username=payload.username,
                password_hash=password_hash,
                role="employee",  # 公开注册固定创建普通员工账号。
                employee=employee,
                is_active=True,
            )
            db.add(user)

            # flush 执行 INSERT 并取得自增 ID，提交成功后才返回响应。
            db.flush()
            result = UserInfoResponse.model_validate(user)
    except IntegrityError as exc:
        # 两个请求可能同时通过用户名预查，数据库唯一约束负责兜底。
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="注册信息与已有记录冲突",
        ) from exc

    return result


@router.get("/me", response_model=UserInfoResponse)
def read_me(
    current_user: Annotated[SysUser, Depends(get_current_user)],
) -> UserInfoResponse:
    # Pydantic 在本次请求的会话关闭前读取关联的 employee。
    return UserInfoResponse.model_validate(current_user)
