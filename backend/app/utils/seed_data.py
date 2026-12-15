"""Load TalentPulse's synthetic dataset with ``python -m app.utils.seed_data``.

Run from ``backend`` after initializing the local database with ``sql/init.sql``.
The fixed demonstration credentials are intended for the local demo database.
"""

import argparse
from collections.abc import Iterator
from dataclasses import dataclass
from math import ceil, exp
from random import Random

import bcrypt
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.entities import Department, EmployeeProfile, SysUser


DEMO_EMP_NO = "EMP0001"
DEMO_EMP_NAME = "林晨"
RANDOM_SEED = 42


@dataclass(frozen=True)
class DepartmentSeed:
    code: str
    name: str
    manager: str
    headcount: int
    sample_count: int
    roles: tuple[str, ...]
    overtime_offset: float
    salary_multiplier: float


DEPARTMENTS = (
    DepartmentSeed(
        "INFRA",
        "基础架构部",
        "周景行",
        118,
        108,
        ("平台研发工程师", "云原生工程师", "站点可靠性工程师"),
        3,
        1.06,
    ),
    DepartmentSeed(
        "AI",
        "AI 算法部",
        "许知远",
        110,
        102,
        ("算法工程师", "机器学习工程师", "数据工程师"),
        4,
        1.13,
    ),
    DepartmentSeed(
        "FRONTEND",
        "前端体验部",
        "顾思宁",
        90,
        82,
        ("前端工程师", "交互研发工程师", "设计系统工程师"),
        -2,
        0.98,
    ),
    DepartmentSeed(
        "MIDDLE",
        "业务中台部",
        "沈明哲",
        136,
        123,
        ("后端工程师", "业务平台工程师", "系统集成工程师"),
        2,
        1.00,
    ),
    DepartmentSeed(
        "QA",
        "质量效能部",
        "叶舒云",
        94,
        85,
        ("测试开发工程师", "自动化测试工程师", "研发效能工程师"),
        -4,
        0.92,
    ),
)

SURNAMES = tuple("陈林张李王赵刘周徐许孙高何郭罗梁宋郑冯谢唐蒋沈韩曹邓顾叶范姚胡程苏")
GIVEN_NAMES = (
    "嘉宁",
    "子谦",
    "语桐",
    "景然",
    "歆然",
    "泽宇",
    "婉清",
    "明轩",
    "书瑶",
    "宇航",
    "雅文",
    "启航",
    "舒扬",
    "彦辰",
    "晓妍",
    "浩然",
    "芷晴",
    "思齐",
    "可欣",
    "铭远",
    "清越",
    "一诺",
    "安琪",
    "明睿",
    "予涵",
    "亦航",
    "星妍",
    "俊熙",
    "心瑜",
    "云帆",
)
SALARY_BY_LEVEL = {"P5": 15.0, "P6": 22.0, "P7": 31.0, "P8": 43.0}


@dataclass(frozen=True)
class WorkPattern:
    """Feature means for a work pattern used only to synthesize observations."""

    overtime: float
    projects: float
    commit_score: float
    evaluation: float
    satisfaction: float
    tenure: float
    promotion_gap: float
    trainings: float


CORE = WorkPattern(20, 3.1, 89, 90, 0.79, 4.5, 1.1, 5.4)
OVERLOADED = WorkPattern(43, 4.9, 77, 78, 0.44, 4.0, 2.4, 2.6)
STALLED = WorkPattern(23, 2.6, 57, 68, 0.51, 6.3, 3.9, 1.6)
STEADY = WorkPattern(12, 2.2, 72, 79, 0.72, 3.0, 1.3, 3.2)


def _bounded(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(value, maximum))


def _job_level(experience: float) -> str:
    if experience < 3.5:
        return "P5"
    if experience < 7.0:
        return "P6"
    if experience < 11.0:
        return "P7"
    return "P8"


def _departure_probability(employee: EmployeeProfile, reference_salary: float) -> float:
    overtime = employee.overtime_hours
    satisfaction = employee.satisfaction_level
    promotion_gap = employee.years_since_promotion
    projects = employee.project_count
    pay_premium = employee.monthly_salary / reference_salary - 1.0
    trainings = min(employee.training_times, 6)

    log_odds = (
        -1.95
        + 0.058 * (overtime - 24)
        + 5.4 * (0.60 - satisfaction)
        + 0.36 * (promotion_gap - 2)
        + 0.23 * (projects - 3)
        + 0.07 * (employee.unused_leave_days - 7)
        - 2.4 * pay_premium
        - 0.13 * (trainings - 3)
    )
    if overtime > 45 and satisfaction < 0.42 and (promotion_gap >= 3 or projects >= 5):
        log_odds += 0.75
    if pay_premium >= 0.10 and trainings >= 3 and employee.monthly_hours <= 185:
        log_odds -= 0.45
    return 1.0 / (1.0 + exp(-log_odds))


def _demo_employee() -> EmployeeProfile:
    return EmployeeProfile(
        emp_no=DEMO_EMP_NO,
        name=DEMO_EMP_NAME,
        job_title="平台研发工程师",
        job_level="P6",
        age=29,
        tenure_years=4.6,
        monthly_hours=213.5,
        overtime_hours=49.5,
        project_count=5,
        commit_score=84.0,
        last_eval_score=86.5,
        satisfaction_level=0.390,
        monthly_salary=21.8,
        years_since_promotion=3.2,
        unused_leave_days=13,
        training_times=2,
        is_left_history=False,
    )


def generate_employees() -> Iterator[tuple[str, EmployeeProfile]]:
    """Yield department codes and transient profiles in a repeatable order."""
    feature_rng = Random(RANDOM_SEED)
    label_rng = Random(RANDOM_SEED + 1)
    names = [f"{surname}{given}" for surname in SURNAMES for given in GIVEN_NAMES]
    feature_rng.shuffle(names)
    departments = [
        department
        for department in DEPARTMENTS
        for _ in range(department.sample_count - (department.code == "INFRA"))
    ]
    feature_rng.shuffle(departments)
    yield "INFRA", _demo_employee()

    for number, (department, name) in enumerate(
        zip(departments, names[: len(departments)], strict=True), start=2
    ):
        pattern = feature_rng.choices(
            (CORE, OVERLOADED, STALLED, STEADY), weights=(25, 25, 19, 31)
        )[0]
        tenure = round(_bounded(feature_rng.gauss(pattern.tenure, 1.8), 0.3, 12.0), 1)
        prior_experience = _bounded(feature_rng.gauss(3.2, 2.6), 0, 13)
        experience = tenure + prior_experience
        level = _job_level(experience + feature_rng.gauss(0, 1.1))
        projects = round(_bounded(feature_rng.gauss(pattern.projects, 1.0), 1, 7))
        overtime_mean = (
            pattern.overtime
            + department.overtime_offset
            + 2 * (projects - pattern.projects)
        )
        overtime = round(_bounded(feature_rng.gauss(overtime_mean, 8), 1, 72), 1)
        monthly_hours = round(
            _bounded(feature_rng.gauss(163, 6), 145, 180) + overtime, 1
        )
        evaluation = _bounded(feature_rng.gauss(pattern.evaluation, 7), 45, 99)
        reference_salary = SALARY_BY_LEVEL[level] * department.salary_multiplier
        salary_factor = 1 + 0.004 * (evaluation - 80) + feature_rng.gauss(0, 0.14)
        satisfaction = feature_rng.gauss(pattern.satisfaction, 0.10)
        satisfaction -= 0.005 * (overtime - pattern.overtime)
        satisfaction += 0.20 * (salary_factor - 1)
        unused_leave_mean = 1.5 + 0.16 * overtime + 0.45 * (projects - 2)

        employee = EmployeeProfile(
            emp_no=f"EMP{number:04d}",
            name=name,
            job_title=feature_rng.choice(department.roles),
            job_level=level,
            age=22 + ceil(experience + feature_rng.uniform(0, 3)),
            tenure_years=tenure,
            monthly_hours=monthly_hours,
            overtime_hours=overtime,
            project_count=projects,
            commit_score=round(
                _bounded(feature_rng.gauss(pattern.commit_score, 8), 30, 99), 2
            ),
            last_eval_score=round(evaluation, 2),
            satisfaction_level=round(_bounded(satisfaction, 0.08, 0.97), 3),
            monthly_salary=round(
                reference_salary * _bounded(salary_factor, 0.68, 1.42), 2
            ),
            years_since_promotion=round(
                _bounded(feature_rng.gauss(pattern.promotion_gap, 0.85), 0, tenure), 1
            ),
            unused_leave_days=round(
                _bounded(feature_rng.gauss(unused_leave_mean, 2.7), 0, 24)
            ),
            training_times=round(
                _bounded(feature_rng.gauss(pattern.trainings, 1.45), 0, 10)
            ),
        )
        # Bernoulli sampling preserves both outcomes among otherwise similar people.
        departure_probability = _departure_probability(employee, reference_salary)
        employee.is_left_history = label_rng.random() < departure_probability
        yield department.code, employee


@dataclass(frozen=True)
class SeedResult:
    departments_added: int
    employees_added: int
    users_added: int
    historical_departures: int


def _seed_demo_users(db: Session, employee: EmployeeProfile) -> int:
    existing = {
        account.username.lower(): account
        for account in db.scalars(
            select(SysUser).where(SysUser.username.in_(("admin", "emp001")))
        )
    }
    if employee.is_left_history:
        raise ValueError(f"{DEMO_EMP_NO} 已标记为离职，无法用作在职员工演示账号。")

    added = 0
    for username, password, role, profile in (
        ("admin", "Admin@123", "admin", None),
        ("emp001", "Emp@123", "employee", employee),
    ):
        account = existing.get(username)
        if account is not None:
            if not account.is_active or account.role != role:
                raise ValueError(f"已有账号 {username} 的状态或角色与演示配置冲突。")
            if profile is not None and account.employee_id != profile.id:
                raise ValueError(f"已有账号 {username} 未绑定演示档案 {DEMO_EMP_NO}。")
            continue

        if profile is not None and profile.name != DEMO_EMP_NAME:
            raise ValueError(f"{DEMO_EMP_NO} 已被占用，无法为该档案创建演示账号。")
        db.add(
            SysUser(
                username=username,
                role=role,
                employee=profile,
                is_active=True,
                password_hash=bcrypt.hashpw(
                    password.encode("utf-8"), bcrypt.gensalt()
                ).decode("ascii"),
            )
        )
        added += 1
    return added


def seed_data(db: Session) -> SeedResult:
    """Insert missing demo records within the caller's transaction."""
    departments = {
        department.dept_code.upper(): department
        for department in db.scalars(
            select(Department).where(
                Department.dept_code.in_([item.code for item in DEPARTMENTS])
            )
        )
    }
    departments_added = 0
    for item in DEPARTMENTS:
        if item.code not in departments:
            department = Department(
                dept_code=item.code,
                name=item.name,
                manager_name=item.manager,
                target_headcount=item.headcount,
            )
            db.add(department)
            departments[item.code] = department
            departments_added += 1

    profiles = list(generate_employees())
    employees = {
        employee.emp_no.upper(): employee
        for employee in db.scalars(
            select(EmployeeProfile).where(
                EmployeeProfile.emp_no.in_(
                    [employee.emp_no for _, employee in profiles]
                )
            )
        )
    }
    employees_added = 0
    for code, employee in profiles:
        if employee.emp_no not in employees:
            employee.department = departments[code]
            db.add(employee)
            employees[employee.emp_no] = employee
            employees_added += 1

    db.flush()
    users_added = _seed_demo_users(db, employees[DEMO_EMP_NO])
    return SeedResult(
        departments_added,
        employees_added,
        users_added,
        sum(employee.is_left_history for employee in employees.values()),
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="向本地演示数据库写入 TalentPulse 仿真种子数据。"
    )
    parser.parse_args()
    try:
        with SessionLocal.begin() as db:
            result = seed_data(db)
    except ValueError as error:
        parser.exit(1, f"种子数据写入失败，事务已回滚。{error}\n")
    except SQLAlchemyError as error:
        parser.exit(
            1,
            f"种子数据写入失败（{type(error).__name__}）。请检查 .env、MySQL 连接及 sql/init.sql。\n",
        )

    sample_count = sum(department.sample_count for department in DEPARTMENTS)
    print(
        f"本次新增 {result.departments_added} 个部门、{result.employees_added} 条员工档案、"
        f"{result.users_added} 个演示账号。"
    )
    print(
        f"{sample_count} 条演示档案中有 {result.historical_departures} 条历史离职样本。"
    )


if __name__ == "__main__":
    main()
