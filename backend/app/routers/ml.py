from typing import Annotated

from fastapi import APIRouter, Depends, Path
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_admin
from app.models.entities import SysUser
from app.schemas.dto import (
    MlActivateResponse,
    MlModelRunOut,
    MlTrainResponse,
    PredictionDetailOut,
    WhatIfRequest,
    WhatIfResponse,
)
from app.services import ml_engine


router = APIRouter(prefix="/api/ml", tags=["机器学习引擎"], dependencies=[Depends(require_admin)])
DbSession = Annotated[Session, Depends(get_db)]
AdminUser = Annotated[SysUser, Depends(require_admin)]
EntityId = Annotated[int, Path(gt=0, le=2**63 - 1)]


@router.post("/train", response_model=MlTrainResponse)
def train(db: DbSession, admin: AdminUser) -> MlTrainResponse:
    return ml_engine.train_models(db, admin.id)


@router.get("/runs", response_model=list[MlModelRunOut])
def runs(db: DbSession) -> list[MlModelRunOut]:
    return ml_engine.list_runs(db)


@router.post("/runs/{run_id}/activate", response_model=MlActivateResponse)
def activate(run_id: EntityId, db: DbSession) -> MlActivateResponse:
    return ml_engine.activate_run(db, run_id)


@router.post("/predict/{employee_id}", response_model=PredictionDetailOut)
def predict(employee_id: EntityId, db: DbSession) -> PredictionDetailOut:
    return ml_engine.predict_employee(db, employee_id)


@router.post("/what-if", response_model=WhatIfResponse)
def what_if(payload: WhatIfRequest, db: DbSession) -> WhatIfResponse:
    return ml_engine.simulate_retention(db, payload)
