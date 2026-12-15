from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_admin
from app.models.entities import SysUser
from app.schemas.dto import DashboardOverviewOut, DashboardPersonalOut
from app.services import dashboard_service


router = APIRouter(prefix="/api/dashboard", tags=["BI 驾驶舱"])
DbSession = Annotated[Session, Depends(get_db)]


@router.get("/overview", response_model=DashboardOverviewOut, dependencies=[Depends(require_admin)])
def overview(db: DbSession) -> DashboardOverviewOut:
    return dashboard_service.dashboard_overview(db)


@router.get("/personal", response_model=DashboardPersonalOut)
def personal(db: DbSession, user: Annotated[SysUser, Depends(get_current_user)]) -> DashboardPersonalOut:
    return dashboard_service.dashboard_personal(db, user.employee_id)
