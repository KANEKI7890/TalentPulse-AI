import logging
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import TypedDict
from uuid import uuid4

import joblib
import numpy as np
import pandas as pd
from fastapi import HTTPException
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    silhouette_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.utils.class_weight import compute_sample_weight
from sqlalchemy import Engine, select, text, update
from sqlalchemy.orm import Session
from threadpoolctl import threadpool_limits

from app.models.entities import EmployeeProfile, MlModelRun, RiskPrediction
from app.schemas.dto import (
    MlActivateResponse,
    MlModelRunOut,
    MlTrainResponse,
    PredictionDetailOut,
    RiskFactorOut,
    RiskLevel,
    WhatIfRequest,
    WhatIfResponse,
)


logger = logging.getLogger(__name__)
ARTIFACT_DIR = Path(__file__).resolve().parents[2] / "ml_artifacts"
RANDOM_STATE = 42
BUNDLE_VERSION = 1
# risk_prediction stores PCA coordinates as DECIMAL(8, 4).
MAX_PCA_COORDINATE = 9999.9999

# Each feature has a display label and the direction of its heuristic risk contribution.
FEATURES = {
    "tenure_years": ("司龄", -1),
    "monthly_hours": ("月均总工时", 1),
    "overtime_hours": ("月均加班时长", 1),
    "project_count": ("并行项目数", 1),
    "commit_score": ("代码活跃度评分", -1),
    "last_eval_score": ("最近绩效评分", -1),
    "satisfaction_level": ("满意度", -1),
    "monthly_salary": ("月薪（千元）", -1),
    "years_since_promotion": ("距上次晋升年数", 1),
    "unused_leave_days": ("未休年假天数", 1),
    "training_times": ("年度培训次数", -1),
    "dept_load_ratio": ("加班占比", 1),
}
FEATURE_COLUMNS = list(FEATURES)
STATE_COLUMNS = [
    "monthly_hours", "overtime_hours", "last_eval_score", "satisfaction_level",
    "commit_score", "years_since_promotion",
]
_write_lock = Lock()


class FeatureImportance(TypedDict):
    feature: str
    label: str
    importance: float


class ModelBundle(TypedDict):
    bundle_version: int
    classifier: Pipeline
    kmeans_pipeline: Pipeline
    pca_pipeline: Pipeline
    cluster_label_map: dict[int, str]
    feature_medians: dict[str, float]
    feature_stds: dict[str, float]
    feature_importances: list[FeatureImportance]


@contextmanager
def _write_transaction(db: Session) -> Iterator[None]:
    # Authentication read from this session. Start the ML transaction on a fresh snapshot.
    db.rollback()
    bind = db.get_bind()
    if not isinstance(bind, Engine) or bind.dialect.name != "mysql":
        with _write_lock, db.begin():
            yield
        return

    # The advisory lock spans the commit and serializes ML writes across API workers.
    lock_name = "CONCAT('talentpulse:ml:', SHA1(DATABASE()))"
    with bind.connect() as lock_connection:
        if lock_connection.scalar(text(f"SELECT GET_LOCK({lock_name}, 0)")) != 1:
            raise HTTPException(status_code=409, detail="已有模型训练或预测刷新正在进行")
        try:
            with db.begin():
                yield
        finally:
            lock_connection.execute(text(f"SELECT RELEASE_LOCK({lock_name})"))


def _add_load_ratio(frame: pd.DataFrame) -> pd.DataFrame:
    return frame.assign(dept_load_ratio=frame["overtime_hours"] / frame["monthly_hours"].clip(lower=1.0))


def _features(employees: Sequence[EmployeeProfile]) -> pd.DataFrame:
    columns = FEATURE_COLUMNS[:-1]
    frame = pd.DataFrame.from_records(
        ({feature: getattr(employee, feature) for feature in columns} for employee in employees),
        columns=columns,
    ).astype(float)
    return _add_load_ratio(frame)


def _cluster_labels(centers: np.ndarray) -> dict[int, str]:
    # K-Means is fit on scaled states, so the centroid coordinates are comparable.
    hours, overtime, evaluation, satisfaction, commits, promotion_gap = centers.T
    remaining = set(range(len(centers)))
    mapping = {}
    for scores, label in (
        (hours + overtime - satisfaction, "过劳倦怠高危群"),
        (promotion_gap - commits, "成长停滞期"),
        (evaluation + commits, "高潜核心骨干"),
    ):
        cluster_id = max(remaining, key=lambda index: (scores[index], -index))
        mapping[cluster_id] = label
        remaining.remove(cluster_id)
    mapping[remaining.pop()] = "稳定贡献者"
    return mapping


def _state_models(frame: pd.DataFrame) -> tuple[Pipeline, Pipeline, dict[int, str], float]:
    states = frame[STATE_COLUMNS]
    if len(states) < 5 or len(states.drop_duplicates()) < 4:
        raise HTTPException(status_code=422, detail="K-Means 需要至少 5 条档案及 4 种不同的状态特征组合")

    kmeans = KMeans(n_clusters=4, random_state=RANDOM_STATE, n_init=10)
    kmeans_pipeline = Pipeline([("scaler", StandardScaler()), ("kmeans", kmeans)])
    pca_pipeline = Pipeline([("scaler", StandardScaler()), ("pca", PCA(n_components=2))])
    clusters = kmeans_pipeline.fit_predict(states)
    if len(np.unique(clusters)) != kmeans.n_clusters:
        raise HTTPException(status_code=422, detail="现有状态特征无法形成 4 个有效簇")
    scaled_states = kmeans_pipeline.named_steps["scaler"].transform(states)
    quality = float(silhouette_score(scaled_states, clusters))
    pca_pipeline.fit(states)
    return kmeans_pipeline, pca_pipeline, _cluster_labels(kmeans.cluster_centers_), quality


def _feature_importances(
    model: LogisticRegression | RandomForestClassifier | GradientBoostingClassifier,
) -> list[FeatureImportance]:
    if isinstance(model, LogisticRegression):
        weights = np.abs(model.coef_[0])
        total = weights.sum()
        if total:
            weights = weights / total
    else:
        weights = model.feature_importances_

    importances: list[FeatureImportance] = [
        {"feature": feature, "label": FEATURES[feature][0], "importance": float(weight)}
        for feature, weight in zip(FEATURE_COLUMNS, weights, strict=True)
    ]
    return sorted(importances, key=lambda item: item["importance"], reverse=True)


def _train_models(
    employees: Sequence[EmployeeProfile], run_tag: str, creator_id: int,
) -> list[tuple[MlModelRun, ModelBundle]]:
    frame = _features(employees)
    targets = np.array([int(employee.is_left_history) for employee in employees])
    # With a 20% holdout, five records would put just one record in the test set.
    if len(targets) < 6 or min(np.bincount(targets, minlength=2)) < 2:
        raise HTTPException(status_code=422, detail="训练需要足够的在职和历史离职档案")

    train, test, y_train, y_test = train_test_split(
        frame, targets, test_size=.2, stratify=targets, random_state=RANDOM_STATE,
    )
    if len(np.unique(y_train)) != 2 or len(np.unique(y_test)) != 2:
        raise HTTPException(status_code=422, detail="分层切分后训练集和测试集均须包含在职和历史离职样本")

    feature_medians = train.median().to_dict()
    feature_stds = train.std(ddof=0).to_dict()
    models = (
        ("LogisticRegression", LogisticRegression(
            max_iter=1000, class_weight="balanced", random_state=RANDOM_STATE,
        )),
        ("RandomForest", RandomForestClassifier(
            n_estimators=200, min_samples_leaf=5, class_weight="balanced", random_state=RANDOM_STATE,
        )),
        ("GradientBoosting", GradientBoostingClassifier(min_samples_leaf=5, random_state=RANDOM_STATE)),
    )
    trained = []
    with threadpool_limits(limits=1):
        # State clustering describes the roster and is independent of supervised features/metrics.
        kmeans, pca, cluster_labels, silhouette = _state_models(frame)
        for name, model in models:
            classifier = Pipeline([("scaler", StandardScaler()), ("clf", model)])
            if isinstance(model, GradientBoostingClassifier):
                classifier.fit(train, y_train, clf__sample_weight=compute_sample_weight("balanced", y_train))
            else:
                classifier.fit(train, y_train)
            y_pred = classifier.predict(test)
            y_score = classifier.predict_proba(test)[:, 1]
            importances = _feature_importances(model)
            run = MlModelRun(
                run_tag=run_tag, algorithm_name=name, train_samples=len(train), test_samples=len(test),
                accuracy=float(accuracy_score(y_test, y_pred)),
                precision_score=float(precision_score(y_test, y_pred, zero_division=0)),
                recall_score=float(recall_score(y_test, y_pred, zero_division=0)),
                f1_score=float(f1_score(y_test, y_pred, zero_division=0)),
                roc_auc=float(roc_auc_score(y_test, y_score)), silhouette_score=silhouette,
                feature_importances_json=importances,
                confusion_matrix_json=confusion_matrix(y_test, y_pred, labels=[0, 1]).tolist(),
                model_path=f"ml_artifacts/{run_tag}_{name}.joblib", is_active=False, created_by=creator_id,
            )
            bundle = ModelBundle(
                bundle_version=BUNDLE_VERSION, classifier=classifier,
                kmeans_pipeline=kmeans, pca_pipeline=pca, cluster_label_map=cluster_labels,
                feature_medians=feature_medians, feature_stds=feature_stds,
                feature_importances=importances,
            )
            trained.append((run, bundle))
    return trained


def _save_bundle(run: MlModelRun, bundle: ModelBundle) -> None:
    try:
        ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
        # Training IDs are unique and artifact files are never overwritten.
        with (ARTIFACT_DIR / Path(run.model_path).name).open("xb") as output:
            joblib.dump(bundle, output, compress=3)
    except OSError as exc:
        logger.exception("Could not save model bundle for run %s", run.id)
        raise HTTPException(status_code=503, detail="模型文件写入失败，模型未激活") from exc


def _bundle_path(run: MlModelRun) -> Path:
    relative_path = Path(run.model_path)
    expected_name = f"{run.run_tag}_{run.algorithm_name}.joblib"
    if relative_path.parts != ("ml_artifacts", expected_name):
        raise ValueError("Unexpected bundle path")
    root = ARTIFACT_DIR.resolve(strict=True)
    path = (root / expected_name).resolve(strict=True)
    if path.parent != root or path.name != expected_name or not path.is_file() or path.stat().st_size == 0:
        raise ValueError("Missing or invalid bundle file")
    return path


def model_bundle_available(run: MlModelRun) -> bool:
    try:
        _bundle_path(run)
    except (OSError, RuntimeError, ValueError):
        return False
    return True


def _load_bundle(run: MlModelRun) -> ModelBundle:
    try:
        # joblib deserializes pickle data. Only server-generated local bundles are read here.
        bundle = joblib.load(_bundle_path(run))
        if not isinstance(bundle, dict) or not ModelBundle.__required_keys__ <= bundle.keys():
            raise ValueError("Incomplete model bundle")
        if bundle["bundle_version"] != BUNDLE_VERSION:
            raise ValueError("Unsupported model bundle version")
    except Exception as exc:
        logger.exception("Could not load model bundle for run %s", run.id)
        raise HTTPException(status_code=503, detail="模型文件不可用，请重新训练或切换模型") from exc
    return bundle


def _risk_level(probability: float) -> RiskLevel:
    if probability >= .70:
        return "HIGH"
    if probability >= .40:
        return "MEDIUM"
    return "LOW"


def _risk_factors(features: dict[str, float], bundle: ModelBundle) -> list[RiskFactorOut]:
    ranked = []
    for importance in bundle["feature_importances"]:
        feature = importance["feature"]
        baseline = bundle["feature_medians"][feature]
        std = bundle["feature_stds"][feature]
        value = features[feature]
        label, sign = FEATURES[feature]
        if std <= 1e-12:
            continue
        contribution = (value - baseline) / std * sign * importance["importance"]
        if contribution > 0:
            ranked.append((contribution, feature, label, value, baseline))

    total = sum(factor[0] for factor in ranked)
    ranked.sort(key=lambda item: item[0], reverse=True)
    return [
        RiskFactorOut(
            feature=feature, label=label, value=round(value, 5), baseline=round(baseline, 5),
            impact=round(contribution / total, 4),
            description=f"{label} {value:.4g}，{'高于' if value > baseline else '低于'}训练样本中位数 {baseline:.4g}",
        )
        for contribution, feature, label, value, baseline in ranked[:5]
    ]


def _predictions(
    employees: Sequence[EmployeeProfile], run_id: int, bundle: ModelBundle,
) -> list[PredictionDetailOut]:
    if not employees:
        return []
    frame = _features(employees)
    states = frame[STATE_COLUMNS]
    probabilities = bundle["classifier"].predict_proba(frame)[:, 1]
    cluster_ids = bundle["kmeans_pipeline"].predict(states)
    coordinates = bundle["pca_pipeline"].transform(states)
    coordinates = np.clip(coordinates, -MAX_PCA_COORDINATE, MAX_PCA_COORDINATE)
    predicted_at = datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)
    results = []
    for employee, features, raw_probability, cluster, (pca_x, pca_y) in zip(
        employees, frame.to_dict(orient="records"), probabilities, cluster_ids, coordinates, strict=True,
    ):
        probability = round(float(raw_probability), 4)
        cluster_id = int(cluster)
        results.append(PredictionDetailOut(
            employee_id=employee.id, model_run_id=run_id, risk_probability=probability,
            risk_level=_risk_level(probability), cluster_id=cluster_id,
            cluster_label=bundle["cluster_label_map"][cluster_id],
            pca_x=round(float(pca_x), 4), pca_y=round(float(pca_y), 4),
            top_factors=_risk_factors(features, bundle), predicted_at=predicted_at,
        ))
    return results


def _save_predictions(db: Session, results: list[PredictionDetailOut]) -> None:
    if not results:
        return
    statement = select(RiskPrediction).where(RiskPrediction.model_run_id == results[0].model_run_id)
    if len(results) == 1:
        statement = statement.where(RiskPrediction.employee_id == results[0].employee_id)
    existing = {
        item.employee_id: item for item in db.scalars(
            statement.order_by(RiskPrediction.predicted_at, RiskPrediction.id),
        )
    }
    for result in results:
        snapshot = existing.get(result.employee_id)
        values = result.model_dump(exclude={"top_factors"})
        values["top_factors_json"] = [factor.model_dump() for factor in result.top_factors]
        if snapshot is None:
            db.add(RiskPrediction(**values))
        else:
            for field, value in values.items():
                setattr(snapshot, field, value)


def _activate_and_refresh(db: Session, run: MlModelRun, bundle: ModelBundle) -> int:
    employees = db.scalars(
        select(EmployeeProfile).order_by(EmployeeProfile.id).with_for_update()
        .execution_options(populate_existing=True),
    ).all()
    results = _predictions(employees, run.id, bundle)
    db.execute(update(MlModelRun).where(
        MlModelRun.id != run.id, MlModelRun.is_active.is_(True),
    ).values(is_active=False))
    run.is_active = True
    _save_predictions(db, results)
    db.flush()
    return len(results)


def train_models(db: Session, creator_id: int) -> MlTrainResponse:
    with _write_transaction(db):
        employees = db.scalars(select(EmployeeProfile).order_by(EmployeeProfile.emp_no)).all()
        run_tag = f"run_{datetime.now(timezone.utc):%Y%m%d_%H%M%S}_{uuid4().hex[:12]}"
        trained = _train_models(employees, run_tag, creator_id)
        db.add_all(run for run, _ in trained)
        db.flush()
        best, best_bundle = max(trained, key=lambda pair: (pair[0].roc_auc, pair[0].f1_score))
        refreshed = _activate_and_refresh(db, best, best_bundle)
        # Commit the DB changes only after all three bundles have been written successfully.
        for run, bundle in trained:
            _save_bundle(run, bundle)
        return MlTrainResponse(
            run_tag=run_tag, active_run_id=best.id, predictions_refreshed=refreshed,
            runs=[MlModelRunOut.model_validate(run) for run, _ in trained],
        )


def list_runs(db: Session) -> list[MlModelRunOut]:
    return [MlModelRunOut.model_validate(run) for run in db.scalars(
        select(MlModelRun).order_by(MlModelRun.created_at.desc(), MlModelRun.id.desc()),
    )]


def activate_run(db: Session, run_id: int) -> MlActivateResponse:
    with _write_transaction(db):
        run = db.get(MlModelRun, run_id)
        if run is None:
            raise HTTPException(status_code=404, detail="模型训练记录不存在")
        refreshed = _activate_and_refresh(db, run, _load_bundle(run))
        return MlActivateResponse(active_run=MlModelRunOut.model_validate(run), predictions_refreshed=refreshed)


def _active_run(db: Session) -> MlModelRun:
    run = db.scalar(select(MlModelRun).where(MlModelRun.is_active.is_(True)).order_by(
        MlModelRun.created_at.desc(), MlModelRun.id.desc(),
    ).limit(1))
    if run is None:
        raise HTTPException(status_code=409, detail="暂无激活模型，请先训练模型")
    return run


def _employee(db: Session, employee_id: int, *, lock: bool = False) -> EmployeeProfile:
    employee = db.get(EmployeeProfile, employee_id, with_for_update=lock)
    if employee is None:
        raise HTTPException(status_code=404, detail="员工档案不存在")
    return employee


def predict_employee(db: Session, employee_id: int) -> PredictionDetailOut:
    with _write_transaction(db):
        employee = _employee(db, employee_id, lock=True)
        run = _active_run(db)
        results = _predictions([employee], run.id, _load_bundle(run))
        _save_predictions(db, results)
        return results[0]


def simulate_retention(db: Session, payload: WhatIfRequest) -> WhatIfResponse:
    employee = _employee(db, payload.employee_id)
    run = _active_run(db)
    original = _features([employee])
    adjusted = original.copy()
    adjusted["monthly_salary"] *= 1 + payload.salary_delta_pct / 100
    if payload.overtime_delta_hours:
        adjusted["overtime_hours"] = (adjusted["overtime_hours"] + payload.overtime_delta_hours).clip(lower=0)
        adjusted["monthly_hours"] = (adjusted["monthly_hours"] + payload.overtime_delta_hours).clip(lower=120)
    if payload.project_delta:
        adjusted["project_count"] = (adjusted["project_count"] + payload.project_delta).clip(lower=1)
    if payload.promotion_reset:
        adjusted["years_since_promotion"] = 0.0
    adjusted["satisfaction_level"] = (adjusted["satisfaction_level"] + payload.satisfaction_boost).clip(0, 1)
    adjusted = _add_load_ratio(adjusted)

    bundle = _load_bundle(run)
    comparison = pd.concat([original, adjusted], ignore_index=True)
    before, after = (round(float(value), 4) for value in bundle["classifier"].predict_proba(comparison)[:, 1])
    original_level, adjusted_level = _risk_level(before), _risk_level(after)
    return WhatIfResponse(
        employee_id=employee.id, model_run_id=run.id, original_probability=before, adjusted_probability=after,
        original_risk_level=original_level, adjusted_risk_level=adjusted_level,
        risk_reduction=round(before - after, 4), risk_level_changed=original_level != adjusted_level,
    )
