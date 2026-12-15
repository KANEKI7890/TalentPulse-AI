from collections import defaultdict
from statistics import fmean

from fastapi import HTTPException
from sqlalchemy import and_, case, func, select
from sqlalchemy.orm import Session, joinedload

from app.models.entities import Department, EmployeeProfile, MlModelRun, RiskPrediction
from app.schemas.dto import (
    ClusterFeatureMeans,
    DashboardActiveModel,
    DashboardClusterStats,
    DashboardKpis,
    DashboardOvertimePoint,
    DashboardOverviewOut,
    DashboardPcaPoint,
    DashboardPersonalOut,
    DepartmentRiskStats,
    EmployeeBrief,
    PersonalRadarMetric,
)


PERSONAL_METRICS = (
    ("monthly_hours", "月均总工时", "小时", 240),
    ("overtime_hours", "月均加班", "小时", 60),
    ("commit_score", "代码活跃度", "分", 100),
    ("last_eval_score", "绩效评分", "分", 100),
    ("satisfaction_level", "工作满意度", "比例", 1),
    ("training_times", "年度培训", "次", 12),
    ("unused_leave_days", "未休年假", "天", 20),
)
MIN_DEPARTMENT_SAMPLE = 3


def active_run(db: Session) -> MlModelRun | None:
    return db.scalar(
        select(MlModelRun)
        .where(MlModelRun.is_active.is_(True))
        .order_by(MlModelRun.created_at.desc(), MlModelRun.id.desc())
        .limit(1),
    )


def employee_prediction(db: Session, employee_id: int, run: MlModelRun | None) -> RiskPrediction | None:
    if run is None:
        return None
    return db.scalar(
        select(RiskPrediction)
        .where(RiskPrediction.model_run_id == run.id, RiskPrediction.employee_id == employee_id)
        .order_by(RiskPrediction.predicted_at.desc(), RiskPrediction.id.desc())
        .limit(1),
    )


def _latest_predictions(run: MlModelRun | None):
    return (
        select(
            RiskPrediction.id,
            RiskPrediction.employee_id,
            func.row_number().over(
                partition_by=RiskPrediction.employee_id,
                order_by=(RiskPrediction.predicted_at.desc(), RiskPrediction.id.desc()),
            ).label("rank"),
        )
        .where(RiskPrediction.model_run_id == (run.id if run else None))
        .subquery()
    )


def dashboard_summary(
    db: Session, run: MlModelRun | None,
) -> tuple[DashboardKpis, list[DepartmentRiskStats]]:
    latest = _latest_predictions(run)
    statement = (
        select(
            Department.id.label("dept_id"), Department.dept_code,
            Department.name.label("dept_name"),
            func.count(EmployeeProfile.id).label("total_employees"),
            func.count(case((EmployeeProfile.is_left_history.is_(False), 1))).label("active_employees"),
            func.count(case((RiskPrediction.risk_level == "LOW", 1))).label("low"),
            func.count(case((RiskPrediction.risk_level == "MEDIUM", 1))).label("medium"),
            func.count(case((RiskPrediction.risk_level == "HIGH", 1))).label("high"),
            func.avg(RiskPrediction.risk_probability).label("average_risk_probability"),
            func.avg(EmployeeProfile.overtime_hours).label("average_overtime_hours"),
        )
        .outerjoin(EmployeeProfile, EmployeeProfile.dept_id == Department.id)
        .outerjoin(latest, and_(latest.c.employee_id == EmployeeProfile.id, latest.c.rank == 1))
        .outerjoin(RiskPrediction, RiskPrediction.id == latest.c.id)
        .group_by(Department.id, Department.dept_code, Department.name)
        .order_by(Department.id)
    )
    departments = [DepartmentRiskStats.model_validate(row) for row in db.execute(statement).mappings()]
    weights = [dept.low + dept.medium + dept.high for dept in departments]
    predicted = sum(weights)
    weighted_probability = sum(
        (dept.average_risk_probability or 0) * count
        for dept, count in zip(departments, weights, strict=True)
    )
    return DashboardKpis(
        total_employees=sum(dept.total_employees for dept in departments),
        active_employees=sum(dept.active_employees for dept in departments),
        predicted_employees=predicted,
        high_risk_count=sum(dept.high for dept in departments),
        medium_risk_count=sum(dept.medium for dept in departments),
        average_risk_probability=round(weighted_probability / predicted, 4) if predicted else None,
        active_model=DashboardActiveModel.model_validate(run) if run else None,
    ), departments


def dashboard_overview(db: Session) -> DashboardOverviewOut:
    run = active_run(db)
    kpis, departments = dashboard_summary(db, run)
    latest = _latest_predictions(run)
    rows = db.execute(
        select(EmployeeProfile, Department.name, RiskPrediction)
        .join(EmployeeProfile.department)
        .outerjoin(latest, and_(latest.c.employee_id == EmployeeProfile.id, latest.c.rank == 1))
        .outerjoin(RiskPrediction, RiskPrediction.id == latest.c.id)
        .order_by(EmployeeProfile.id),
    )

    pca_points = []
    overtime_points = []
    clusters: dict[tuple[int, str], list[EmployeeProfile]] = defaultdict(list)
    for employee, dept_name, prediction in rows:
        overtime_points.append(DashboardOvertimePoint(
            employee_id=employee.id, name=employee.name, overtime_hours=employee.overtime_hours,
            satisfaction_level=employee.satisfaction_level,
            risk_level=prediction.risk_level if prediction else None,
        ))
        if prediction is None:
            continue
        pca_points.append(DashboardPcaPoint(
            employee_id=employee.id, emp_no=employee.emp_no, name=employee.name, dept_name=dept_name,
            pca_x=prediction.pca_x, pca_y=prediction.pca_y, cluster_label=prediction.cluster_label,
            risk_level=prediction.risk_level, risk_probability=prediction.risk_probability,
        ))
        clusters[(prediction.cluster_id, prediction.cluster_label)].append(employee)

    return DashboardOverviewOut(
        kpis=kpis, dept_risk_stats=departments, pca_points=pca_points,
        overtime_satisfaction_points=overtime_points,
        cluster_stats=[
            DashboardClusterStats(
                cluster_id=cluster_id, cluster_label=label, employee_count=len(members),
                feature_means=ClusterFeatureMeans(**{
                    field: round(fmean(getattr(member, field) for member in members), 4)
                    for field in ClusterFeatureMeans.model_fields
                }),
            )
            for (cluster_id, label), members in sorted(clusters.items())
        ],
        feature_importances=run.feature_importances_json if run else [],
    )


def employee_profile(db: Session, employee_id: int | None) -> EmployeeProfile:
    if employee_id is None:
        raise HTTPException(status_code=404, detail="当前账号未绑定员工档案")
    employee = db.get(EmployeeProfile, employee_id, options=(joinedload(EmployeeProfile.department),))
    if employee is None:
        raise HTTPException(status_code=404, detail="员工档案不存在")
    return employee


def dashboard_personal(db: Session, employee_id: int | None) -> DashboardPersonalOut:
    employee = employee_profile(db, employee_id)
    count, *averages = db.execute(
        select(func.count(EmployeeProfile.id), *(
            func.avg(getattr(EmployeeProfile, key)) for key, _, _, _ in PERSONAL_METRICS
        ))
        .where(EmployeeProfile.dept_id == employee.dept_id, EmployeeProfile.is_left_history.is_(False)),
    ).one()
    metrics = []
    for (key, label, unit, reference_max), average in zip(PERSONAL_METRICS, averages, strict=True):
        own_value = float(getattr(employee, key))
        # Avoid publishing an average that can reveal a single colleague's measurements.
        department_average = round(float(average), 4) if count >= MIN_DEPARTMENT_SAMPLE else None
        metrics.append(PersonalRadarMetric(
            key=key, label=label, unit=unit, personal_value=own_value,
            department_average=department_average, max_value=max(reference_max, own_value, department_average or 0),
        ))

    if employee.overtime_hours >= 35 or employee.monthly_hours >= 200:
        hint = "高负载冲刺期 · 建议合理安排调休"
    elif employee.training_times >= 4:
        hint = "技术成长活跃期 · 建议沉淀实践经验"
    else:
        hint = "工作节奏平稳期 · 建议保持复盘与学习"
    return DashboardPersonalOut(
        employee=EmployeeBrief.model_validate(employee), dept_name=employee.department.name,
        radar_metrics=metrics, status_hint=hint,
    )
