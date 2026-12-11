from datetime import datetime
from typing import Any, List, Optional

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.mysql import MEDIUMTEXT
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Department(Base):
    """R&D department table."""

    __tablename__ = "department"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    dept_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    manager_name: Mapped[str] = mapped_column(String(64), nullable=False)
    target_headcount: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )

    employees: Mapped[List["EmployeeProfile"]] = relationship(
        back_populates="department"
    )


class EmployeeProfile(Base):
    """R&D employee profile and engineering effectiveness features."""

    __tablename__ = "employee_profile"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    emp_no: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    dept_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("department.id", ondelete="RESTRICT", onupdate="CASCADE"),
        nullable=False,
        index=True,
    )
    job_title: Mapped[str] = mapped_column(String(64), nullable=False)
    job_level: Mapped[str] = mapped_column(String(16), nullable=False)
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    tenure_years: Mapped[float] = mapped_column(
        Numeric(4, 1, asdecimal=False), nullable=False
    )
    monthly_hours: Mapped[float] = mapped_column(
        Numeric(5, 1, asdecimal=False), nullable=False
    )
    overtime_hours: Mapped[float] = mapped_column(
        Numeric(5, 1, asdecimal=False), nullable=False
    )
    project_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    commit_score: Mapped[float] = mapped_column(
        Numeric(5, 2, asdecimal=False), nullable=False
    )
    last_eval_score: Mapped[float] = mapped_column(
        Numeric(5, 2, asdecimal=False), nullable=False
    )
    satisfaction_level: Mapped[float] = mapped_column(
        Numeric(4, 3, asdecimal=False), nullable=False
    )
    monthly_salary: Mapped[float] = mapped_column(
        Numeric(6, 2, asdecimal=False), nullable=False
    )
    years_since_promotion: Mapped[float] = mapped_column(
        Numeric(4, 1, asdecimal=False), nullable=False, default=0.0
    )
    unused_leave_days: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    training_times: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_left_history: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    department: Mapped["Department"] = relationship(back_populates="employees")
    user_accounts: Mapped[List["SysUser"]] = relationship(back_populates="employee")
    predictions: Mapped[List["RiskPrediction"]] = relationship(
        back_populates="employee", cascade="all, delete-orphan"
    )
    ai_logs: Mapped[List["AiAdviceLog"]] = relationship(back_populates="employee")


class SysUser(Base):
    """System login account and RBAC role table."""

    __tablename__ = "sys_user"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="employee")
    employee_id: Mapped[Optional[int]] = mapped_column(
        BigInteger,
        ForeignKey("employee_profile.id", ondelete="SET NULL", onupdate="CASCADE"),
        nullable=True,
        index=True,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    employee: Mapped[Optional["EmployeeProfile"]] = relationship(
        back_populates="user_accounts"
    )
    model_runs: Mapped[List["MlModelRun"]] = relationship(back_populates="creator")
    ai_logs: Mapped[List["AiAdviceLog"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class MlModelRun(Base):
    """Machine learning training run and evaluation metrics table."""

    __tablename__ = "ml_model_run"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    run_tag: Mapped[str] = mapped_column(String(64), nullable=False)
    algorithm_name: Mapped[str] = mapped_column(String(64), nullable=False)
    train_samples: Mapped[int] = mapped_column(Integer, nullable=False)
    test_samples: Mapped[int] = mapped_column(Integer, nullable=False)
    accuracy: Mapped[float] = mapped_column(
        Numeric(6, 4, asdecimal=False), nullable=False
    )
    precision_score: Mapped[float] = mapped_column(
        Numeric(6, 4, asdecimal=False), nullable=False
    )
    recall_score: Mapped[float] = mapped_column(
        Numeric(6, 4, asdecimal=False), nullable=False
    )
    f1_score: Mapped[float] = mapped_column(
        Numeric(6, 4, asdecimal=False), nullable=False
    )
    roc_auc: Mapped[float] = mapped_column(
        Numeric(6, 4, asdecimal=False), nullable=False
    )
    silhouette_score: Mapped[float] = mapped_column(
        Numeric(6, 4, asdecimal=False), nullable=False
    )
    feature_importances_json: Mapped[Any] = mapped_column(JSON, nullable=False)
    confusion_matrix_json: Mapped[Any] = mapped_column(JSON, nullable=False)
    model_path: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, index=True
    )
    created_by: Mapped[Optional[int]] = mapped_column(
        BigInteger,
        ForeignKey("sys_user.id", ondelete="SET NULL", onupdate="CASCADE"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )

    creator: Mapped[Optional["SysUser"]] = relationship(back_populates="model_runs")
    predictions: Mapped[List["RiskPrediction"]] = relationship(
        back_populates="model_run", cascade="all, delete-orphan"
    )


class RiskPrediction(Base):
    """Employee attrition risk prediction and clustering persona result table."""

    __tablename__ = "risk_prediction"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    employee_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("employee_profile.id", ondelete="CASCADE", onupdate="CASCADE"),
        nullable=False,
        index=True,
    )
    model_run_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("ml_model_run.id", ondelete="CASCADE", onupdate="CASCADE"),
        nullable=False,
        index=True,
    )
    risk_probability: Mapped[float] = mapped_column(
        Numeric(5, 4, asdecimal=False), nullable=False
    )
    risk_level: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    cluster_id: Mapped[int] = mapped_column(Integer, nullable=False)
    cluster_label: Mapped[str] = mapped_column(String(32), nullable=False)
    pca_x: Mapped[float] = mapped_column(
        Numeric(8, 4, asdecimal=False), nullable=False
    )
    pca_y: Mapped[float] = mapped_column(
        Numeric(8, 4, asdecimal=False), nullable=False
    )
    top_factors_json: Mapped[Any] = mapped_column(JSON, nullable=False)
    predicted_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )

    employee: Mapped["EmployeeProfile"] = relationship(back_populates="predictions")
    model_run: Mapped["MlModelRun"] = relationship(back_populates="predictions")


class AiAdviceLog(Base):
    """DeepSeek LLM diagnosis and interactive Q&A log table."""

    __tablename__ = "ai_advice_log"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    employee_id: Mapped[Optional[int]] = mapped_column(
        BigInteger,
        ForeignKey("employee_profile.id", ondelete="SET NULL", onupdate="CASCADE"),
        nullable=True,
        index=True,
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("sys_user.id", ondelete="CASCADE", onupdate="CASCADE"),
        nullable=False,
        index=True,
    )
    scene_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    prompt_snapshot: Mapped[str] = mapped_column(Text, nullable=False)
    response_markdown: Mapped[str] = mapped_column(MEDIUMTEXT, nullable=False)
    model_name: Mapped[str] = mapped_column(
        String(64), nullable=False, default="deepseek-chat"
    )
    token_usage: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    latency_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )

    employee: Mapped[Optional["EmployeeProfile"]] = relationship(
        back_populates="ai_logs"
    )
    user: Mapped["SysUser"] = relationship(back_populates="ai_logs")
