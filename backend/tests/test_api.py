import csv
import io
from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import BigInteger, create_engine, event, select, text
from sqlalchemy.dialects.mysql import MEDIUMTEXT
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.security import create_access_token
from app.main import app
from app.models.entities import MlModelRun, RiskPrediction, SysUser
from app.utils.seed_data import seed_data


@compiles(BigInteger, "sqlite")
def sqlite_primary_key(type_, compiler, **kwargs):
    return "INTEGER"


@compiles(MEDIUMTEXT, "sqlite")
def sqlite_text(type_, compiler, **kwargs):
    return "TEXT"


@pytest.fixture
def api(monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _record):
        connection.isolation_level = None
        connection.execute("PRAGMA foreign_keys=ON")

    @event.listens_for(engine, "begin")
    def begin_transaction(connection):
        connection.exec_driver_sql("BEGIN")

    Base.metadata.create_all(engine)
    sessions = sessionmaker(engine, autoflush=False)
    with sessions.begin() as db:
        seed_data(db)
        db.flush()
        headers = {
            user.username: {"Authorization": f"Bearer {create_access_token(user.id)}"}
            for user in db.scalars(select(SysUser))
        }

    def test_db():
        with sessions() as db:
            yield db

    monkeypatch.setitem(app.dependency_overrides, get_db, test_db)
    try:
        with TestClient(app) as client:
            yield client, headers["admin"], headers["emp001"], sessions
    finally:
        engine.dispose()


def employee_payload(dept_id):
    return {
        "emp_no": "TEST_007", "name": "示例研发", "dept_id": dept_id,
        "job_title": "研发工程师", "job_level": "P6", "age": 28, "tenure_years": 3,
        "monthly_hours": 173, "overtime_hours": 16, "commit_score": 82,
        "last_eval_score": 85, "satisfaction_level": .73, "monthly_salary": 21,
    }


def test_department_and_employee_crud(api):
    client, admin, employee, _ = api
    department = {"dept_code": "TEST", "name": "测试部门", "manager_name": "测试负责人"}
    assert client.post("/api/departments", headers=employee, json=department).status_code == 403
    created = client.post("/api/departments", headers=admin, json=department)
    assert created.status_code == 201, created.text
    dept_id = created.json()["id"]
    assert created.json()["employee_count"] == 0
    assert client.post("/api/departments", headers=admin, json=department).status_code == 409

    payload = employee_payload(dept_id)
    assert client.post("/api/employees", headers=admin, json={**payload, "age": 71}).status_code == 422
    created = client.post("/api/employees", headers=admin, json=payload)
    assert created.status_code == 201, created.text
    profile = created.json()
    employee_id = profile["id"]
    path = f"/api/employees/{employee_id}"
    assert profile["dept_name"] == "测试部门" and profile["latest_prediction"] is None
    assert client.post("/api/employees", headers=admin, json=payload).status_code == 409

    filters = {"keyword": "_007", "dept_id": dept_id, "job_level": "P6", "page": 1, "page_size": 1}
    for keyword in ("_007", "示例研"):
        result = client.get("/api/employees", headers=admin, params={**filters, "keyword": keyword})
        assert result.status_code == 200, result.text
        assert result.json()["total"] == 1 and result.json()["items"][0]["id"] == employee_id
    assert client.get("/api/employees", headers=admin, params={**filters, "page": 2}).json()["items"] == []
    departments = client.get("/api/departments", headers=employee).json()
    assert next(dept for dept in departments if dept["id"] == dept_id)["employee_count"] == 1

    assert client.put(path, headers=admin, json={"age": None}).status_code == 422
    assert client.put(path, headers=admin, json={"overtime_hours": 190}).status_code == 422
    updated = client.put(path, headers=admin, json={"job_level": "P7", "dept_id": departments[0]["id"]})
    assert updated.status_code == 200, updated.text
    assert updated.json()["job_level"] == "P7" and updated.json()["name"] == payload["name"]
    assert updated.json()["dept_name"] == departments[0]["name"]
    assert client.delete(path, headers=admin).status_code == 204
    assert client.get(path, headers=admin).status_code == 404


def test_employee_privacy_and_latest_active_prediction(api):
    client, admin, employee, sessions = api
    current = client.get("/api/employees/me", headers=employee)
    assert current.status_code == 200, current.text
    assert current.json()["emp_no"] == "EMP0001"
    employee_id = current.json()["id"]

    with sessions.begin() as db:
        for active in (True, False):
            run = MlModelRun(
                run_tag=f"test_{active}", algorithm_name="RandomForest", train_samples=400,
                test_samples=100, accuracy=.9, precision_score=.9, recall_score=.9, f1_score=.9,
                roc_auc=.9, silhouette_score=.3, feature_importances_json=[],
                confusion_matrix_json=[], model_path="test.joblib", is_active=active,
            )
            for probability in (.2, .8) if active else (.99,):
                db.add(RiskPrediction(
                    employee_id=employee_id, model_run=run, risk_probability=probability,
                    risk_level="HIGH" if probability >= .7 else "LOW", cluster_id=1,
                    cluster_label="测试画像", pca_x=0, pca_y=0, top_factors_json=[],
                    predicted_at=datetime(2026, 1, 2 if active else 3),
                ))

    for path in ("", "/export-csv", "/template-csv", f"/{employee_id + 1}"):
        assert client.get(f"/api/employees{path}", headers=employee).status_code == 403
    assert client.post("/api/employees/import-csv", headers=employee, files={"file": ("test.csv", b"emp_no\n")}).status_code == 403
    for path in ("/me", f"/{employee_id}"):
        profile = client.get(f"/api/employees{path}", headers=employee).json()
        assert profile["emp_no"] == "EMP0001"
        assert {"is_left_history", "latest_prediction", "risk_probability", "risk_level", "cluster_label"}.isdisjoint(profile)

    result = client.get("/api/employees", headers=admin, params={"keyword": "EMP0001", "risk_level": "HIGH"})
    assert result.status_code == 200, result.text
    assert result.json()["total"] == 1
    assert result.json()["items"][0]["latest_prediction"]["risk_probability"] == .8
    detail = client.get(f"/api/employees/{employee_id}", headers=admin).json()
    assert detail["latest_prediction"]["cluster_label"] == "测试画像"
    assert "is_left_history" in detail
    assert client.delete(f"/api/employees/{employee_id}", headers=admin).status_code == 204
    assert client.get("/api/employees/me", headers=employee).status_code == 404
    with sessions() as db:
        assert db.scalar(select(RiskPrediction.id).where(RiskPrediction.employee_id == employee_id)) is None


def test_csv_round_trip_with_partial_failures(api):
    client, admin, _, sessions = api
    with sessions.begin() as db:
        db.execute(text("""
            CREATE TRIGGER reject_test_row BEFORE INSERT ON employee_profile
            WHEN NEW.emp_no = 'BAD-WRITE'
            BEGIN SELECT RAISE(ABORT, 'test database constraint'); END
        """))

    paths = client.get("/openapi.json").json()["paths"]
    for suffix in ("template-csv", "export-csv"):
        content = paths[f"/api/employees/{suffix}"]["get"]["responses"]["200"]["content"]
        assert content["text/csv"]["schema"]["format"] == "binary"

    template = client.get("/api/employees/template-csv", headers=admin)
    assert template.content.startswith(b"\xef\xbb\xbf")
    sample = next(csv.DictReader(io.StringIO(template.content.decode("utf-8-sig"))))
    dept = next(dept for dept in client.get("/api/departments", headers=admin).json()
                if dept["dept_code"] == sample["dept_code"])

    output = io.StringIO(newline="")
    fields = [key for key in sample if key != "dept_code"] + ["dept_name"]
    writer = csv.DictWriter(output, fields, extrasaction="ignore")
    writer.writeheader()
    writer.writerow({**sample, "emp_no": "0007", "name": "批量员工", "dept_name": dept["name"]})
    writer.writerow({"emp_no": "EMP0001", "name": "中文更新"})
    writer.writerow({**sample, "emp_no": "BAD-AGE", "age": 99})
    writer.writerow({**sample, "emp_no": "BAD-WRITE", "dept_name": dept["name"]})
    writer.writerow({**sample, "emp_no": "0008", "name": "次行正常", "dept_name": dept["name"]})
    output.write(",".join(["extra"] * (len(fields) + 1)) + "\r\n")
    result = client.post("/api/employees/import-csv", headers=admin, files={
        "file": ("员工.csv", output.getvalue().encode("gbk"), "text/csv"),
    })
    assert result.status_code == 200, result.text
    report = result.json()
    assert [report[key] for key in ("total_rows", "inserted", "updated", "failed")] == [6, 2, 1, 3]
    assert [error["row"] for error in report["errors"]] == [4, 5, 7]

    result = client.get("/api/employees/export-csv", headers=admin, params={"keyword": "批量员工"})
    assert result.status_code == 200, result.text
    assert result.content.startswith(b"\xef\xbb\xbf")
    assert result.headers["content-disposition"] == 'attachment; filename="employees_export.csv"'
    rows = list(csv.DictReader(io.StringIO(result.content.decode("utf-8-sig"))))
    assert len(rows) == 1 and rows[0]["emp_no"] == "0007" and rows[0]["name"] == "批量员工"
    assert rows[0]["risk_probability"] == ""
    repeat = client.post("/api/employees/import-csv", headers=admin, files={"file": ("export.csv", result.content)})
    assert repeat.json()["updated"] == 1 and repeat.json()["failed"] == 0
    assert client.post("/api/employees/import-csv", headers=admin, files={"file": ("test.txt", b"emp_no\n")}).status_code == 400
    too_large = b"#" * (5 * 1024 * 1024 + 1)
    assert client.post("/api/employees/import-csv", headers=admin, files={"file": ("test.csv", too_large)}).status_code == 413
