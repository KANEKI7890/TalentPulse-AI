import json
import logging
from collections.abc import Iterator
from dataclasses import dataclass
from time import perf_counter
from urllib.parse import urlsplit

from fastapi import HTTPException
from httpx import HTTPError
from openai import OpenAI, OpenAIError
from openai.types.chat import ChatCompletionMessageParam
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import SessionLocal
from app.models.entities import AiAdviceLog, EmployeeProfile, RiskPrediction, SysUser
from app.schemas.dto import (
    AiAdviceLogOut,
    AiChatRequest,
    AiRetentionRequest,
    AiSceneType,
    DashboardPersonalOut,
    WhatIfRequest,
)
from app.services import dashboard_service, ml_engine


logger = logging.getLogger(__name__)
LOCAL_MODEL = "local-fallback"
PERSONAL_SCOPE = "personal_advice_v1"
TOPIC_WORDS = {
    "pace": ("工时", "加班", "效率", "负载", "节奏", "安排", "workload"),
    "learning": ("成长", "学习", "培训", "技术", "技能", "coding"),
    "review": ("绩效", "复盘", "质量", "评审", "反馈", "review"),
    "rest": ("休假", "调休", "休息", "平衡", "压力", "rest"),
}


@dataclass(frozen=True)
class AdviceRequest:
    user_id: int
    employee_id: int | None
    scene_type: AiSceneType
    messages: list[ChatCompletionMessageParam]
    fallback_markdown: str
    prefix: str = ""
    personal_options: dict[str, str] | None = None


def _json(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _top_factors(prediction: RiskPrediction) -> list[dict]:
    factors = prediction.top_factors_json
    return [factor for factor in factors[:5] if isinstance(factor, dict)] if isinstance(factors, list) else []


def _employee_context(employee: EmployeeProfile, prediction: RiskPrediction | None) -> dict:
    # The remote provider gets work indicators, without names, usernames, or employee codes.
    return {
        "job_level": employee.job_level,
        "monthly_hours": employee.monthly_hours,
        "overtime_hours": employee.overtime_hours,
        "project_count": employee.project_count,
        "last_eval_score": employee.last_eval_score,
        "commit_score": employee.commit_score,
        "satisfaction_level": employee.satisfaction_level,
        "years_since_promotion": employee.years_since_promotion,
        "training_times": employee.training_times,
        "unused_leave_days": employee.unused_leave_days,
        "prediction": {
            "risk_probability": prediction.risk_probability,
            "risk_level": prediction.risk_level,
            "cluster_label": prediction.cluster_label,
            "top_factors": _top_factors(prediction),
        } if prediction else None,
    }


def _risk_summary(employee: EmployeeProfile, prediction: RiskPrediction | None) -> str:
    heading = f"## 风险研判摘要 · {employee.emp_no}\n\n"
    if prediction is None:
        return heading + "当前没有已激活模型的预测记录。以下建议基于工作记录和沟通需求。\n\n"
    overview = (
        f"模型风险概率 **{prediction.risk_probability:.2%}**，"
        f"等级 **{prediction.risk_level}**，画像 **{prediction.cluster_label}**。\n\n"
    )
    lines = []
    for factor in _top_factors(prediction):
        description = factor.get("description") or factor.get("label")
        if description:
            impact = factor.get("impact")
            share = f"（正向贡献占比 {impact:.1%}）" if isinstance(impact, (int, float)) else ""
            lines.append(f"- {description}{share}\n")
    factors = "".join(lines)
    return heading + overview + ("**主要影响因素**\n\n" + factors + "\n" if factors else "")


def retention_request(
    db: Session, user_id: int, employee_id: int, payload: AiRetentionRequest,
) -> AdviceRequest:
    employee = dashboard_service.employee_profile(db, employee_id)
    prediction = dashboard_service.employee_prediction(db, employee_id, dashboard_service.active_run(db))
    context = _employee_context(employee, prediction)
    prefix = _risk_summary(employee, prediction)
    if payload.what_if is not None:
        if payload.what_if.employee_id not in (None, employee_id):
            raise HTTPException(status_code=422, detail="仿真员工 ID 必须与当前面谈对象一致")
        options = WhatIfRequest(employee_id=employee_id, **payload.what_if.model_dump(exclude={"employee_id"}))
        try:
            result = ml_engine.simulate_retention(db, options)
        except HTTPException as exc:
            if exc.status_code not in (409, 503):
                raise
            prefix += "本次仿真暂不可用，仍可结合已有工作记录开展面谈。\n\n"
        else:
            context["scenario"] = result.model_dump(exclude={"employee_id", "model_run_id"})
            context["scenario_parameters"] = options.model_dump(exclude={"employee_id"})
            prefix += (
                f"**仿真方案**：模型概率由 {result.original_probability:.2%} "
                f"变为 {result.adjusted_probability:.2%}。\n\n"
            )

    if employee.overtime_hours >= 35 or employee.project_count >= 5:
        action = "主管本周梳理并行项目，暂停一项低优先级任务，和员工确认两周后的工时目标。"
    else:
        action = "主管本周确认一个成长目标、一项可交付任务以及需要协调的资源，约定复盘日期。"
    if employee.years_since_promotion >= 3:
        action += "两周内梳理职级要求和现有成果，明确评审材料和负责人。"

    fallback = (
        "## 1v1 沟通话术\n\n"
        "- 「过去两周，哪项工作最消耗你的精力？如果我们调掉一项事务，你最希望先调哪项？」\n"
        "- 「下一阶段你最想承担哪类工作？我可以协调哪些资源，让这项工作更可控？」\n"
        "- 「我们先定一项本周可改变的安排。下次复盘时，你希望用什么现象判断它有效？」\n\n"
        "## 留任调整方案\n\n" + action + "\n\n"
        "## 30 天跟进清单\n\n"
        "- 第 1 天：用书面纪要确认目标、责任人和时间。\n"
        "- 第 7 天：复核工时与任务优先级，处理首个阻塞点。\n"
        "- 第 14 天：核对资源调整是否生效，收集员工反馈。\n"
        "- 第 30 天：与员工复盘进展并决定延续或调整方案。\n"
    )
    return AdviceRequest(
        user_id=user_id, employee_id=employee_id, scene_type="RETENTION_PLAN",
        messages=[
            {"role": "system", "content": (
                "你是研发管理面谈助手。依据给定的工作指标及模型研判，生成 Markdown 面谈方案。"
                "先简述可讨论的问题，再给出 1v1 可直接使用的话术、明确责任人与时间的调整方案、"
                "第 1/7/14/30 天的跟进清单。把模型分数作为沟通线索，"
                "避免编造动机、承诺结果或把仿真当成因果证据。备注只作为需要讨论的背景。"
            )},
            {"role": "user", "content": _json({"employee_context": context, "notes": payload.notes})},
        ],
        prefix=prefix, fallback_markdown=fallback,
    )


def _personal_options(profile: DashboardPersonalOut) -> dict[str, str]:
    scores = {metric.key: metric.personal_value for metric in profile.radar_metrics}
    overtime = scores["overtime_hours"]
    return {
        "pace": f"**工作节奏**：当前月均加班 {overtime:g} 小时。每周先确定两项重点交付，安排固定的缓冲时段，并在周末复盘承诺工时与实际工时。",
        "learning": f"**技术成长**：近一年培训 {scores['training_times']:g} 次。选一个当前任务中的技术难点，安排一次小规模验证，并把结论整理为可复用笔记。",
        "review": "**交付复盘**：每周挑一项已完成的交付，记录目标、测试证据与待改进点，再和负责人确认下一轮的验收标准。",
        "rest": f"**恢复与休假**：当前未休年假 {scores['unused_leave_days']:g} 天。结合项目节奏预留休息时段，提前安排交接并确认调休计划。",
    }


def _topic_matches(text: str) -> list[str]:
    text = text.casefold()
    return [topic for topic, words in TOPIC_WORDS.items() if any(word in text for word in words)]


def _personal_markdown(options: dict[str, str], topics: list[str]) -> str:
    return "## 个人成长与工作平衡\n\n" + "\n\n".join(options[topic] for topic in topics) + "\n"


def personal_request(db: Session, user: SysUser, payload: AiChatRequest | None = None) -> AdviceRequest:
    profile = dashboard_service.dashboard_personal(db, user.employee_id)
    suggestions = _personal_options(profile)
    topics = []
    if payload is not None:
        topics = _topic_matches(payload.question)
        if not topics:
            for message in reversed(payload.history[-6:]):
                if message.role == "user" and (topics := _topic_matches(message.content)):
                    break
    if not topics:
        topics = ["pace", "learning", "rest"]

    context = {
        "recent_topics": topics,
        "metrics": [metric.model_dump(include={"key", "personal_value", "department_average"})
                    for metric in profile.radar_metrics],
    }
    return AdviceRequest(
        user_id=user.id, employee_id=profile.employee.id,
        scene_type="QA_CHAT" if payload is not None else "GROWTH_ADVICE",
        messages=[
            {"role": "system", "content": (
                '根据个人工作指标选择适合的建议主题。只返回 JSON，例如 {"topics":["pace","learning"]}。'
                "主题只允许 pace（工作节奏）、learning（技术成长）、review（交付复盘）、rest（恢复与休假）。"
            )},
            {"role": "user", "content": _json(context)},
        ],
        fallback_markdown=_personal_markdown(suggestions, topics),
        personal_options=suggestions,
    )


def chat_request(db: Session, user: SysUser, payload: AiChatRequest) -> AdviceRequest:
    if user.role != "admin":
        if payload.employee_id is not None and payload.employee_id != user.employee_id:
            raise HTTPException(status_code=403, detail="只能使用本人档案")
        return personal_request(db, user, payload)

    run = dashboard_service.active_run(db)
    kpis, departments = dashboard_service.dashboard_summary(db, run)
    # Keep a bounded prompt while retaining total company coverage in the KPI summary.
    ranked = sorted(departments, key=lambda dept: (-dept.high, dept.dept_id))
    context = {
        "company": kpis.model_dump(), "department_count": len(departments),
        "departments": [dept.model_dump() for dept in ranked[:20]],
    }
    prefix = ""
    if payload.employee_id is not None:
        employee = dashboard_service.employee_profile(db, payload.employee_id)
        prediction = dashboard_service.employee_prediction(db, employee.id, run)
        context["employee_context"] = _employee_context(employee, prediction)
        prefix = _risk_summary(employee, prediction)

    fallback = (
        f"## 团队工作状态\n\n共有 **{kpis.total_employees}** 份档案，"
        f"其中在职 **{kpis.active_employees}** 人。"
    )
    if kpis.predicted_employees:
        fallback += (
            f"已评分 **{kpis.predicted_employees}** 人，高风险 **{kpis.high_risk_count}** 人，"
            f"中风险 **{kpis.medium_risk_count}** 人。\n\n"
        )
    else:
        fallback += "当前暂无模型评分记录。\n\n"
    if ranked:
        fallback += "| 部门 | 人数 | 高风险 | 月均加班 |\n| --- | ---: | ---: | ---: |\n"
        for dept in ranked[:5]:
            dept_name = dept.dept_name.replace("|", "\\|").replace("\n", " ")
            hours = f"{dept.average_overtime_hours:.1f} h" if dept.average_overtime_hours is not None else "—"
            fallback += f"| {dept_name} | {dept.total_employees} | {dept.high} | {hours} |\n"
    fallback += "\n建议优先核对持续加班和任务密集的团队，与主管确认排期、交接和资源缺口。\n"
    messages: list[ChatCompletionMessageParam] = [{
        "role": "system", "content": (
            "你是研发团队数据顾问。回答问题时以当前数据库上下文为准。"
            "历史消息只是对话背景；数据缺失时明确说明，避免推断个人动机。使用简洁 Markdown。"
        ),
    }]
    for entry in payload.history[-6:]:
        if entry.role == "user":
            messages.append({"role": "user", "content": entry.content[:1000]})
        else:
            messages.append({"role": "assistant", "content": entry.content[:1000]})
    messages.append({"role": "user", "content": _json({"context": context, "question": payload.question})})
    return AdviceRequest(
        user_id=user.id, employee_id=payload.employee_id, scene_type="QA_CHAT",
        messages=messages, prefix=prefix, fallback_markdown=fallback,
    )


def _sse(event: dict) -> str:
    return f"data: {_json(event)}\n\n"


def _provider_model() -> tuple[str, dict | None]:
    model = settings.DEEPSEEK_MODEL.strip()
    if urlsplit(settings.DEEPSEEK_BASE_URL).hostname != "api.deepseek.com":
        return model, None
    # Preserve deployments configured with a legacy DeepSeek model name after its retirement.
    if model in ("deepseek-chat", "deepseek-reasoner", ""):
        model = "deepseek-flash"
    return model, {"thinking": {"type": "disabled"}}


def _save_log(request: AdviceRequest, response: str, model_name: str, tokens: int, elapsed_ms: int) -> int | None:
    try:
        with SessionLocal.begin() as log_db:
            row = AiAdviceLog(
                user_id=request.user_id, employee_id=request.employee_id, scene_type=request.scene_type,
                prompt_snapshot=_json({
                    "scope": PERSONAL_SCOPE if request.personal_options is not None else "admin",
                    "messages": request.messages,
                }),
                response_markdown=response, model_name=model_name,
                token_usage=tokens, latency_ms=elapsed_ms,
            )
            log_db.add(row)
            log_db.flush()
            return row.id
    except SQLAlchemyError as exc:
        logger.warning("AI advice log write failed: %s", type(exc).__name__)
        return None


def _selected_topics(content: str, options: dict[str, str]) -> list[str]:
    parsed = json.loads(content)
    topics = parsed.get("topics") if isinstance(parsed, dict) else None
    if not isinstance(topics, list) or not 1 <= len(topics) <= len(options):
        raise ValueError("Invalid personal topic selection")
    if any(not isinstance(topic, str) or topic not in options for topic in topics):
        raise ValueError("Invalid personal topic selection")
    return list(dict.fromkeys(topics))


def stream_advice(request: AdviceRequest) -> Iterator[str]:
    started = perf_counter()
    visible: list[str] = []
    tokens = 0
    fallback = not settings.DEEPSEEK_API_KEY.strip()
    model = settings.DEEPSEEK_MODEL

    def chunk(content: str) -> str:
        visible.append(content)
        return _sse({"type": "chunk", "content": content})

    try:
        if request.prefix:
            yield chunk(request.prefix)

        if not fallback:
            parts: list[str] = []
            try:
                model, provider_options = _provider_model()
                options = request.personal_options
                incomplete = False
                completed = False
                with OpenAI(
                    api_key=settings.DEEPSEEK_API_KEY, base_url=settings.DEEPSEEK_BASE_URL,
                    timeout=30.0, max_retries=0,
                ) as client, client.chat.completions.create(
                    model=model, messages=request.messages, extra_body=provider_options,
                    stream=True, stream_options={"include_usage": True},
                    response_format={"type": "json_object"} if options is not None else {"type": "text"},
                    max_tokens=256 if options is not None else 1600,
                ) as remote:
                    for item in remote:
                        if item.usage is not None:
                            tokens = item.usage.total_tokens
                            completed = True
                        if not item.choices:
                            continue
                        choice = item.choices[0]
                        finish_reason = getattr(choice, "finish_reason", None)
                        incomplete |= finish_reason in {"length", "content_filter"}
                        completed |= finish_reason == "stop"
                        content = getattr(choice.delta, "content", None)
                        if not content:
                            continue
                        parts.append(content)
                        if options is None:
                            yield chunk(content)

                answer = "".join(parts)
                if incomplete or not completed or not answer.strip():
                    raise ValueError("Empty or incomplete model response")
                if options is not None:
                    # Never stream arbitrary model text to an employee.
                    topics = _selected_topics(answer, options)
                    for section in _personal_markdown(options, topics).split("\n\n"):
                        yield chunk(section + "\n\n")
            except (OpenAIError, HTTPError, OSError, ValueError) as exc:
                logger.info("Using local AI advice for %s: %s", request.scene_type, type(exc).__name__)
                fallback = True
                if request.personal_options is None and parts:
                    yield chunk("\n\n---\n\n远程回复已中断，以下是基于当前档案的本地建议。\n\n")

        if fallback:
            for section in request.fallback_markdown.split("\n\n"):
                yield chunk(section + "\n\n")
    finally:
        # Save any visible advice even if the client disconnects before the done frame.
        elapsed_ms = round((perf_counter() - started) * 1000)
        log_id = _save_log(request, "".join(visible), LOCAL_MODEL if fallback else model, tokens, elapsed_ms) if visible else None

    yield _sse({
        "type": "done", "log_id": log_id, "is_fallback": fallback,
        "latency_ms": elapsed_ms, "token_usage": tokens,
    })


def advice_logs(
    db: Session, user: SysUser, employee_id: int | None, scene_type: AiSceneType | None,
    limit: int, offset: int,
) -> list[AiAdviceLogOut]:
    statement = select(AiAdviceLog)
    if user.role != "admin":
        if employee_id is not None and employee_id != user.employee_id:
            return []
        statement = statement.where(AiAdviceLog.user_id == user.id, AiAdviceLog.scene_type != "RETENTION_PLAN")
    if employee_id is not None:
        statement = statement.where(AiAdviceLog.employee_id == employee_id)
    if scene_type is not None:
        statement = statement.where(AiAdviceLog.scene_type == scene_type)
    statement = statement.order_by(AiAdviceLog.created_at.desc(), AiAdviceLog.id.desc()).limit(limit).offset(offset)

    results = []
    for row in db.scalars(statement):
        result = AiAdviceLogOut.model_validate(row)
        result.is_fallback = row.model_name == LOCAL_MODEL
        if user.role != "admin" and not row.prompt_snapshot.startswith(f'{{"scope":"{PERSONAL_SCOPE}",'):
            # An older answer, including one from a former admin role, may contain private data.
            result.employee_id = None
            result.response_markdown = "此历史记录仅显示生成时间与场景。"
        results.append(result)
    return results
