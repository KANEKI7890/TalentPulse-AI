from datetime import datetime, timedelta, timezone
from typing import Annotated

import bcrypt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.models.entities import SysUser

JWT_ALGORITHM = "HS256"
BCRYPT_MAX_PASSWORD_BYTES = 72

MAX_USER_ID = 2**63 - 1

bearer_scheme = HTTPBearer(auto_error=False, bearerFormat="JWT")


def hash_password(plain: str) -> str:
    password = plain.encode("utf-8")
    if len(password) > BCRYPT_MAX_PASSWORD_BYTES:
        raise ValueError("密码的 UTF-8 编码不能超过 72 字节")
    return bcrypt.hashpw(password, bcrypt.gensalt()).decode("ascii")


def verify_password(plain: str, hashed: str) -> bool:

    try:
        password = plain.encode("utf-8")
        if len(password) > BCRYPT_MAX_PASSWORD_BYTES:
            return False
        return bcrypt.checkpw(password, hashed.encode("ascii"))
    except ValueError:
        return False


def _unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="登录凭证缺失、无效或已过期",
        headers={"WWW-Authenticate": "Bearer"},
    )


def create_access_token(user_id: int) -> str:
    expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=settings.JWT_EXPIRE_MINUTES
    )
    return jwt.encode(
        {"sub": str(user_id), "exp": expires_at},
        settings.JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )


def decode_access_token(token: str) -> int:
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[JWT_ALGORITHM],
            options={"require_sub": True, "require_exp": True},
        )
    except (JWTError, TypeError, ValueError, OverflowError) as exc:
        raise _unauthorized() from exc

    subject: object = payload.get("sub")

    if (
        not isinstance(subject, str)
        or len(subject) > 19
        or not subject.isascii()
        or not subject.isdecimal()
    ):
        raise _unauthorized()

    user_id = int(subject)
    if not 1 <= user_id <= MAX_USER_ID:
        raise _unauthorized()
    return user_id


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> SysUser:

    if credentials is None:
        raise _unauthorized()

    user_id = decode_access_token(credentials.credentials)
    user = db.get(SysUser, user_id)
    if user is None:
        raise _unauthorized()

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="账号已停用",
        )
    return user


def require_admin(
    current_user: Annotated[SysUser, Depends(get_current_user)],
) -> SysUser:

    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="需要管理员权限"
        )
    return current_user
