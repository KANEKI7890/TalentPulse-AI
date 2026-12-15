from typing import Annotated

from fastapi import Depends, FastAPI, Response, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.entities import EmployeeProfile
from app.routers import ai, auth, dashboard, departments, employees, ml
from app.schemas.dto import HealthResponse
from app.services import dashboard_service, ml_engine


app = FastAPI(
    title="TalentPulse AI API",
    version="1.0.0",
    description="企业研发人才画像与员工离职风险预警平台",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get(
    "/api/health",
    response_model=HealthResponse,
    responses={503: {"model": HealthResponse}},
    tags=["系统健康"],
)
def health_check(
    response: Response,
    db: Annotated[Session, Depends(get_db)],
) -> HealthResponse:
    try:
        # 先探测数据库连接，再检查应用所需的表能否查询。
        db.execute(text("SELECT 1"))

        employee_count = db.scalar(select(func.count()).select_from(EmployeeProfile))
        active_run = dashboard_service.active_run(db)
    except SQLAlchemyError:
        db.rollback()
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return HealthResponse(
            status="degraded",
            database="unavailable",
            ml_model_ready=False,
            employee_count=0,
        )

    return HealthResponse(
        status="ok",
        database="connected",
        ml_model_ready=active_run is not None and ml_engine.model_bundle_available(active_run),
        employee_count=employee_count or 0,
    )


# auth.router 已经带有 /api/auth 前缀，挂载时直接使用。
app.include_router(auth.router)
app.include_router(departments.router)
app.include_router(employees.router)
app.include_router(ml.router)
app.include_router(ai.router)
app.include_router(dashboard.router)
