import csv
import io
from collections import defaultdict
from collections.abc import Iterable, Mapping
from typing import Annotated, Literal

import pandas as pd
from fastapi import APIRouter, Depends, File, HTTPException, Path, Query, UploadFile, status
from fastapi.responses import StreamingResponse
from pydantic import ValidationError
from sqlalchemy import Select, and_, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, contains_eager, joinedload, load_only

from app.core.database import get_db
from app.core.security import get_current_user, require_admin
from app.models.entities import Department, EmployeeProfile, MlModelRun, RiskPrediction, SysUser
from app.schemas.dto import (
    CsvImportError,
    CsvImportResponse,
    EmployeeAdminOut,
    EmployeeCreate,
    EmployeePredictionOut,
    EmployeeSelfOut,
    EmployeeUpdate,
    PaginatedEmployeesResponse,
)


router = APIRouter(prefix="/api/employees", tags=["研发人才档案"])
DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[SysUser, Depends(get_current_user)]
EmployeeId = Annotated[int, Path(gt=0, le=2**63 - 1)]
RiskLevel = Literal["LOW", "MEDIUM", "HIGH"]

MAX_CSV_BYTES = 5 * 1024 * 1024
CSV_FIELDS = ("emp_no", "dept_code", *(
    name for name in EmployeeCreate.model_fields if name not in {"emp_no", "dept_id"}
))
CSV_EXPORT_FIELDS = (*CSV_FIELDS, "dept_name", "risk_probability", "risk_level", "cluster_label")
CSV_DOWNLOAD_RESPONSE = {
    200: {"content": {"text/csv": {"schema": {"type": "string", "format": "binary"}}}},
}


def _admin_query(
    keyword: str | None = None,
    dept_id: int | None = None,
    job_level: str | None = None,
    risk_level: RiskLevel | None = None,
) -> Select[tuple[EmployeeProfile, RiskPrediction]]:
    latest_id = (
        select(RiskPrediction.id)
        .join(MlModelRun, RiskPrediction.model_run_id == MlModelRun.id)
        .where(RiskPrediction.employee_id == EmployeeProfile.id, MlModelRun.is_active.is_(True))
        .order_by(RiskPrediction.predicted_at.desc(), RiskPrediction.id.desc())
        .limit(1)
        .correlate(EmployeeProfile)
        .scalar_subquery()
    )
    statement = (
        select(EmployeeProfile, RiskPrediction)
        .join(EmployeeProfile.department)
        .outerjoin(
            RiskPrediction,
            and_(RiskPrediction.employee_id == EmployeeProfile.id, RiskPrediction.id == latest_id),
        )
    )
    if keyword and (term := keyword.strip()):
        pattern = f"%{term.replace('!', '!!').replace('%', '!%').replace('_', '!_')}%"
        statement = statement.where(or_(
            EmployeeProfile.emp_no.ilike(pattern, escape="!"),
            EmployeeProfile.name.ilike(pattern, escape="!"),
        ))
    if dept_id is not None:
        statement = statement.where(EmployeeProfile.dept_id == dept_id)
    if job_level is not None:
        statement = statement.where(EmployeeProfile.job_level == job_level)
    if risk_level is not None:
        statement = statement.where(RiskPrediction.risk_level == risk_level)
    return statement


ADMIN_QUERY_OPTIONS = (
    contains_eager(EmployeeProfile.department),
    load_only(RiskPrediction.risk_probability, RiskPrediction.risk_level, RiskPrediction.cluster_label),
)


def _admin_out(employee: EmployeeProfile, prediction: RiskPrediction | None) -> EmployeeAdminOut:
    profile = EmployeeAdminOut.model_validate(employee)
    if prediction is not None:
        profile.latest_prediction = EmployeePredictionOut.model_validate(prediction)
    return profile


def _admin_detail(db: Session, employee_id: int) -> EmployeeAdminOut:
    statement = (
        _admin_query().where(EmployeeProfile.id == employee_id)
        .options(*ADMIN_QUERY_OPTIONS)
        .execution_options(populate_existing=True)
    )
    row = db.execute(statement).one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="员工档案不存在")
    return _admin_out(*row)


def _self_detail(db: Session, employee_id: int | None) -> EmployeeSelfOut:
    if employee_id is None:
        raise HTTPException(status_code=404, detail="当前账号未绑定员工档案")
    employee = db.get(EmployeeProfile, employee_id, options=(joinedload(EmployeeProfile.department),))
    if employee is None:
        raise HTTPException(status_code=404, detail="员工档案不存在")
    return EmployeeSelfOut.model_validate(employee)


def _check_hours(monthly_hours: float, overtime_hours: float) -> None:
    if overtime_hours > monthly_hours:
        raise HTTPException(status_code=422, detail="月均加班时长不能超过月均总工时")


def _new_employee(payload: EmployeeCreate) -> EmployeeProfile:
    _check_hours(payload.monthly_hours, payload.overtime_hours)
    return EmployeeProfile(**payload.model_dump())


def _update_employee(employee: EmployeeProfile, payload: EmployeeUpdate) -> None:
    changes = payload.model_dump(exclude_unset=True)
    if "monthly_hours" in changes or "overtime_hours" in changes:
        _check_hours(
            changes.get("monthly_hours", employee.monthly_hours),
            changes.get("overtime_hours", employee.overtime_hours),
        )
    for field, value in changes.items():
        setattr(employee, field, value)


def _save_employee(db: Session, employee: EmployeeProfile) -> EmployeeAdminOut:
    try:
        db.add(employee)
        db.flush()
        result = _admin_detail(db, employee.id)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="员工工号已存在或部门已不可用") from exc
    return result


def _validate_department(db: Session, dept_id: int) -> None:
    if db.get(Department, dept_id) is None:
        raise HTTPException(status_code=422, detail="所属部门不存在")


@router.get("", response_model=PaginatedEmployeesResponse, dependencies=[Depends(require_admin)])
def list_employees(
    db: DbSession,
    keyword: Annotated[str | None, Query(max_length=64)] = None,
    dept_id: Annotated[int | None, Query(gt=0, le=2**63 - 1)] = None,
    job_level: Annotated[str | None, Query(min_length=1, max_length=16)] = None,
    risk_level: RiskLevel | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> PaginatedEmployeesResponse:
    statement = _admin_query(keyword, dept_id, job_level, risk_level)
    matching_ids = statement.with_only_columns(EmployeeProfile.id).subquery()
    total = db.scalar(select(func.count()).select_from(matching_ids)) or 0
    offset = (page - 1) * page_size
    items = []
    if offset < total:
        rows = db.execute(
            statement.options(*ADMIN_QUERY_OPTIONS).order_by(EmployeeProfile.id)
            .offset(offset).limit(page_size)
        )
        items = [_admin_out(employee, prediction) for employee, prediction in rows]
    return PaginatedEmployeesResponse(total=total, page=page, page_size=page_size, items=items)


@router.post(
    "", response_model=EmployeeAdminOut, status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
def create_employee(payload: EmployeeCreate, db: DbSession) -> EmployeeAdminOut:
    _validate_department(db, payload.dept_id)
    return _save_employee(db, _new_employee(payload))


@router.get("/me", response_model=EmployeeSelfOut)
def read_self(current_user: CurrentUser, db: DbSession) -> EmployeeSelfOut:
    return _self_detail(db, current_user.employee_id)


def _escape_spreadsheet_text(value: object) -> object:
    # Protect exported user text from being interpreted as spreadsheet formulas.
    if isinstance(value, str) and (
        value.startswith(("'", "\t", "\r", "\n"))
        or value.lstrip().startswith(("=", "+", "-", "@", "＝", "＋", "－", "＠"))
    ):
        return "'" + value
    return value


def _csv_download(
    filename: str, fields: tuple[str, ...], rows: Iterable[Mapping[str, object]],
) -> StreamingResponse:
    output = io.StringIO(newline="")
    writer = csv.writer(output, quoting=csv.QUOTE_ALL)
    writer.writerow(fields)
    for row in rows:
        writer.writerow(_escape_spreadsheet_text(row.get(field)) for field in fields)
    return StreamingResponse(
        iter((output.getvalue().encode("utf-8-sig"),)),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get(
    "/template-csv", dependencies=[Depends(require_admin)],
    response_class=StreamingResponse, responses=CSV_DOWNLOAD_RESPONSE,
)
def download_template(db: DbSession) -> StreamingResponse:
    dept_code = db.scalar(select(Department.dept_code).order_by(Department.id).limit(1))
    sample = {
        "emp_no": "EMP-EXAMPLE", "dept_code": dept_code,
        "name": "示例员工", "job_title": "研发工程师", "job_level": "P5",
        "age": 28, "tenure_years": 3, "monthly_hours": 170, "overtime_hours": 12,
        "project_count": 2, "commit_score": 80, "last_eval_score": 85,
        "satisfaction_level": 0.75, "monthly_salary": 18, "years_since_promotion": 1,
        "unused_leave_days": 3, "training_times": 2, "is_left_history": 0,
    }
    return _csv_download("employees_template.csv", CSV_FIELDS, (sample,))


@router.get(
    "/export-csv", dependencies=[Depends(require_admin)],
    response_class=StreamingResponse, responses=CSV_DOWNLOAD_RESPONSE,
)
def export_employees(
    db: DbSession,
    keyword: Annotated[str | None, Query(max_length=64)] = None,
    dept_id: Annotated[int | None, Query(gt=0, le=2**63 - 1)] = None,
    job_level: Annotated[str | None, Query(min_length=1, max_length=16)] = None,
    risk_level: RiskLevel | None = None,
) -> StreamingResponse:
    statement = _admin_query(keyword, dept_id, job_level, risk_level)
    rows = db.execute(
        statement.options(*ADMIN_QUERY_OPTIONS).order_by(EmployeeProfile.id)
        .execution_options(yield_per=200)
    )

    def csv_rows() -> Iterable[dict[str, object]]:
        for employee, prediction in rows:
            profile = _admin_out(employee, prediction)
            row = profile.model_dump(exclude={"latest_prediction"})
            row.update(dept_code=employee.department.dept_code, is_left_history=int(profile.is_left_history))
            if profile.latest_prediction is not None:
                row.update(profile.latest_prediction.model_dump())
            yield row

    return _csv_download("employees_export.csv", CSV_EXPORT_FIELDS, csv_rows())


def _decode_csv(upload: UploadFile) -> str:
    if not (upload.filename or "").lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="请上传 .csv 文件")
    content = upload.file.read(MAX_CSV_BYTES + 1)
    if len(content) > MAX_CSV_BYTES:
        raise HTTPException(status_code=413, detail="CSV 文件不能超过 5 MB")
    for encoding in ("utf-8-sig", "utf-8", "gbk"):
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise HTTPException(status_code=400, detail="无法解码 CSV，请使用 UTF-8 或 GBK 编码")


def _read_csv(content: str) -> tuple[pd.DataFrame, list[int], list[CsvImportError]]:
    # Validate row widths before pandas can interpret surplus cells as an index.
    # Keeping physical line numbers here also accounts for quoted multiline cells.
    reader = csv.reader(io.StringIO(content, newline=""), strict=True)
    cleaned = io.StringIO(newline="")
    writer = csv.writer(cleaned)
    lines: list[int] = []
    errors: list[CsvImportError] = []
    try:
        headers = [cell.strip().lower() for cell in next(reader, [])]
        if "emp_no" not in headers:
            raise HTTPException(status_code=400, detail="CSV 缺少 emp_no 列")
        if "" in headers or len(headers) != len(set(headers)):
            raise HTTPException(status_code=400, detail="CSV 表头含空列名或重复列名")
        if set(headers).difference(CSV_EXPORT_FIELDS):
            raise HTTPException(status_code=400, detail="CSV 含未知列，请使用下载的模板")
        writer.writerow(headers)

        line = reader.line_num + 1
        for row in reader:
            if any(cell.strip() for cell in row):
                if len(row) > len(headers):
                    errors.append(CsvImportError(row=line, message="字段数量超过表头列数"))
                else:
                    lines.append(line)
                    writer.writerow(row)
            line = reader.line_num + 1
        frame = pd.read_csv(
            io.StringIO(cleaned.getvalue()), dtype=str,
            keep_default_na=False, na_values=[""],
        )
    except (csv.Error, pd.errors.ParserError) as exc:
        raise HTTPException(status_code=400, detail="CSV 格式错误，请检查引号和分隔符") from exc
    return frame.astype(object).where(pd.notna(frame), None), lines, errors


def _clean_cell(value: str) -> str:
    if value.startswith("'") and _escape_spreadsheet_text(value[1:]) != value[1:]:
        value = value[1:]
    return value.strip()


def _department_id(
    code: str | None, name: str | None, codes: dict[str, int], names: dict[str, list[int]],
) -> int:
    if code and code.casefold() in codes:
        return codes[code.casefold()]
    matches = names.get((code or name or "").casefold(), [])
    if len(matches) == 1:
        return matches[0]
    if matches:
        raise ValueError("部门名称不唯一，请填写 dept_code")
    raise ValueError("部门编码或名称不存在")


@router.post("/import-csv", response_model=CsvImportResponse, dependencies=[Depends(require_admin)])
def import_employees(db: DbSession, file: Annotated[UploadFile, File()]) -> CsvImportResponse:
    frame, lines, errors = _read_csv(_decode_csv(file))
    total_rows = len(lines) + len(errors)
    codes: dict[str, int] = {}
    names: dict[str, list[int]] = defaultdict(list)
    for dept_id, code, name in db.execute(select(Department.id, Department.dept_code, Department.name)):
        codes[code.casefold()] = dept_id
        names[name.casefold()].append(dept_id)

    inserted = 0
    updated = 0
    for line, row in zip(lines, frame.itertuples(index=False, name=None), strict=True):
        cells = {
            key: _clean_cell(value) for key, value in zip(frame.columns, row, strict=True)
            if value is not None
        }
        try:
            if not cells.get("emp_no"):
                raise ValueError("emp_no 不能为空")
            code, name = cells.get("dept_code"), cells.get("dept_name")
            values: dict[str, str | int] = {
                field: cells[field] for field in CSV_FIELDS
                if field != "dept_code" and cells.get(field)
            }
            if code or name:
                values["dept_id"] = _department_id(code, name, codes, names)

            # A failed flush rolls back this row without discarding earlier rows.
            with db.begin_nested():
                employee = db.scalar(
                    select(EmployeeProfile).where(EmployeeProfile.emp_no == cells["emp_no"]).with_for_update()
                )
                if employee is None:
                    db.add(_new_employee(EmployeeCreate.model_validate(values)))
                else:
                    _update_employee(employee, EmployeeUpdate.model_validate(values))
                db.flush()
        except ValidationError as exc:
            message = "; ".join(
                f"{'.'.join(map(str, issue['loc']))}: {issue['msg']}"
                for issue in exc.errors(include_url=False, include_input=False)
            )
        except HTTPException as exc:
            message = str(exc.detail)
        except ValueError as exc:
            message = str(exc)
        except IntegrityError:
            message = "员工工号冲突或部门已不可用"
        else:
            if employee is None:
                inserted += 1
            else:
                updated += 1
            continue
        errors.append(CsvImportError(row=line, message=message))

    db.commit()
    return CsvImportResponse(
        total_rows=total_rows, inserted=inserted, updated=updated, failed=len(errors),
        errors=sorted(errors, key=lambda error: error.row),
    )


@router.get("/{employee_id}", response_model=EmployeeAdminOut | EmployeeSelfOut)
def read_employee(
    employee_id: EmployeeId, current_user: CurrentUser, db: DbSession,
) -> EmployeeAdminOut | EmployeeSelfOut:
    if current_user.role == "admin":
        return _admin_detail(db, employee_id)
    if current_user.employee_id != employee_id:
        raise HTTPException(status_code=403, detail="只能查询本人档案")
    return _self_detail(db, employee_id)


@router.put("/{employee_id}", response_model=EmployeeAdminOut, dependencies=[Depends(require_admin)])
def update_employee(employee_id: EmployeeId, payload: EmployeeUpdate, db: DbSession) -> EmployeeAdminOut:
    employee = db.get(EmployeeProfile, employee_id, with_for_update=True)
    if employee is None:
        raise HTTPException(status_code=404, detail="员工档案不存在")
    if payload.dept_id is not None:
        _validate_department(db, payload.dept_id)
    _update_employee(employee, payload)
    return _save_employee(db, employee)


@router.delete("/{employee_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_admin)])
def delete_employee(employee_id: EmployeeId, db: DbSession) -> None:
    employee = db.get(EmployeeProfile, employee_id, with_for_update=True)
    if employee is None:
        raise HTTPException(status_code=404, detail="员工档案不存在")
    db.delete(employee)
    db.commit()
