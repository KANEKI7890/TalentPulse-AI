from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_admin
from app.models.entities import SysUser
from app.schemas.dto import AiAdviceLogOut, AiChatRequest, AiRetentionRequest, AiSceneType
from app.services import deepseek_service


router = APIRouter(prefix="/api/ai", tags=["AI 智能决策顾问"])
DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[SysUser, Depends(get_current_user)]
AdminUser = Annotated[SysUser, Depends(require_admin)]
SSE_RESPONSE = {200: {"content": {"text/event-stream": {"schema": {"type": "string"}}}}}


def _stream(db: Session, request: deepseek_service.AdviceRequest) -> StreamingResponse:
    # The request contains plain data. Release the read connection before waiting for DeepSeek.
    db.close()
    return StreamingResponse(
        deepseek_service.stream_advice(request), media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/retention-plan/{employee_id}", response_class=StreamingResponse, responses=SSE_RESPONSE)
def retention_plan(
    employee_id: Annotated[int, Path(gt=0, le=2**63 - 1)],
    db: DbSession, admin: AdminUser, payload: AiRetentionRequest | None = None,
) -> StreamingResponse:
    request = deepseek_service.retention_request(db, admin.id, employee_id, payload or AiRetentionRequest())
    return _stream(db, request)


@router.post("/growth-advice", response_class=StreamingResponse, responses=SSE_RESPONSE)
def growth_advice(db: DbSession, user: CurrentUser) -> StreamingResponse:
    return _stream(db, deepseek_service.personal_request(db, user))


@router.post("/chat", response_class=StreamingResponse, responses=SSE_RESPONSE)
def chat(payload: AiChatRequest, db: DbSession, user: CurrentUser) -> StreamingResponse:
    return _stream(db, deepseek_service.chat_request(db, user, payload))


@router.get("/logs", response_model=list[AiAdviceLogOut])
def logs(
    db: DbSession, user: CurrentUser,
    employee_id: Annotated[int | None, Query(gt=0, le=2**63 - 1)] = None,
    scene_type: AiSceneType | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=2**31 - 1)] = 0,
) -> list[AiAdviceLogOut]:
    return deepseek_service.advice_logs(db, user, employee_id, scene_type, limit, offset)
