from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_admin
from app.models.entities import Department, EmployeeProfile
from app.schemas.dto import DepartmentCreate, DepartmentOut


router = APIRouter(prefix="/api/departments", tags=["研发部门"])
DbSession = Annotated[Session, Depends(get_db)]


@router.get("", response_model=list[DepartmentOut], dependencies=[Depends(get_current_user)])
def list_departments(db: DbSession) -> list[DepartmentOut]:
    active_counts = (
        select(EmployeeProfile.dept_id, func.count().label("employee_count"))
        .where(EmployeeProfile.is_left_history.is_(False))
        .group_by(EmployeeProfile.dept_id)
        .subquery()
    )
    statement = (
        select(Department, func.coalesce(active_counts.c.employee_count, 0))
        .outerjoin(active_counts, active_counts.c.dept_id == Department.id)
        .order_by(Department.id)
    )
    return [
        DepartmentOut.model_validate(department).model_copy(update={"employee_count": count})
        for department, count in db.execute(statement)
    ]


@router.post(
    "", response_model=DepartmentOut, status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
def create_department(payload: DepartmentCreate, db: DbSession) -> DepartmentOut:
    department = Department(**payload.model_dump())
    try:
        db.add(department)
        db.flush()
        result = DepartmentOut.model_validate(department)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="部门编码已存在") from exc
    return result
