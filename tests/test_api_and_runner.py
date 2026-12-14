import json
import logging
import os
from unittest.mock import patch

import httpx
import pytest
from fastapi.testclient import TestClient

from api.audit import AuditLogger
from api.engine_keycloak import EngineKeycloak
from api.errors import EngineUnavailableError
from api.main import app
from runner.benchmark import extract_valid_sample, load_cases, prepare_benchmark_cases

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def test_keycloak_503_and_timeout_raise_engine_unavailable():
    """#3: EngineKeycloak ném EngineUnavailableError và /authorize trả 503 chuẩn ENGINE_UNAVAILABLE."""
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, json={"error": "upstream down"})

    engine = EngineKeycloak(keycloak_url="http://mock-kc:8080")
    engine.client = httpx.Client(transport=httpx.MockTransport(handler))

    with pytest.raises(EngineUnavailableError) as exc_info:
        engine.authorize("sv_01", "view", "course", "LMS-ATTT01")
    assert exc_info.value.engine == "keycloak"

    def timeout_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out", request=request)

    engine.client = httpx.Client(transport=httpx.MockTransport(timeout_handler))
    with pytest.raises(EngineUnavailableError) as exc_info_to:
        engine.authorize("sv_01", "view", "course", "LMS-ATTT01")
    assert exc_info_to.value.engine == "keycloak"


def test_authorize_endpoint_logs_error_and_returns_503_for_keycloak(tmp_path):
    """#3 + #4: Khi EngineKeycloak lỗi, /authorize ghi log decision='error' và trả 503 ENGINE_UNAVAILABLE."""
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, text="Service Unavailable")

    mock_kc_client = httpx.Client(transport=httpx.MockTransport(handler))
    log_file = tmp_path / "audit.jsonl"
    test_logger = AuditLogger(log_path=str(log_file))

    from api.decision_core import decision_core

    with (
        patch.object(decision_core.engine_keycloak, "client", mock_kc_client),
        patch.object(decision_core, "audit_logger", test_logger),
        patch("api.decision_core.fetch_facts", return_value={"user": None, "resource": None}),
        patch("api.audit.db.execute") as mock_db_exec,
    ):
        decision_core.engine_keycloak.token_cache.clear()
        client = TestClient(app, raise_server_exceptions=False)
        resp = client.post(
            "/authorize",
            json={
                "subject": "sv_01",
                "action": "view",
                "resource": {"type": "course", "id": "LMS-ATTT01"},
                "engine": "keycloak",
            },
        )

    assert resp.status_code == 503
    body = resp.json()
    assert body["decision"] == "error"
    assert body["allow"] is False
    assert body["reason_code"] == "ENGINE_UNAVAILABLE"
    assert body["engine"] == "keycloak"

    # Kiểm tra db.execute nhận decision='error' và JSONL có dòng 'error'
    assert mock_db_exec.called
    assert "error" in mock_db_exec.call_args[0][1]
    entries = [json.loads(line) for line in log_file.read_text(encoding="utf-8").splitlines()]
    assert len(entries) == 1
    assert entries[0]["decision"] == "error"
    assert entries[0]["engine"] == "keycloak"


def test_audit_logger_warns_on_db_failure_and_schema_allows_error(tmp_path, caplog):
    """#4: Schema/migration cho phép 'error' và AuditLogger ghi warning rõ khi DB lỗi."""
    schema_sql = open(os.path.join(ROOT_DIR, "db", "schema.sql"), encoding="utf-8").read()
    migration_sql = open(
        os.path.join(ROOT_DIR, "db", "migrations", "001_decision_log_allow_error.sql"),
        encoding="utf-8",
    ).read()
    assert "CHECK (decision IN ('allow', 'deny', 'error'))" in schema_sql
    assert "CHECK (decision IN ('allow', 'deny', 'error'))" in migration_sql

    audit = AuditLogger(log_path=str(tmp_path / "audit.jsonl"))
    with patch("api.audit.db.execute", side_effect=RuntimeError("db down")):
        with caplog.at_level(logging.WARNING, logger="api.audit"):
            audit.log(
                subject="sv_01",
                action="view",
                resource_type="course",
                resource_id="LMS-ATTT01",
                decision="error",
                reason="ENGINE_UNAVAILABLE: timeout",
                engine="keycloak",
                latency_ms=0.0,
            )

    assert any("DB write failed" in rec.message for rec in caplog.records)


def test_benchmark_excludes_khach_la_and_error_or_zero_samples():
    """#6: benchmark.py loại khach_la (LM09) và lọc mẫu lỗi / <= 0 ms."""
    cases = load_cases(os.path.join(ROOT_DIR, "data", "cases.yaml"))
    valid, excluded = prepare_benchmark_cases(cases)
    assert [c["id"] for c in excluded] == ["LM09"]
    assert all(c["subject"] != "khach_la" for c in valid)
    assert len(valid) == len(cases) - 1

    assert extract_valid_sample(503, {"decision": "error"}) == ("error", None, None)
    assert extract_valid_sample(200, {"decision": "error", "latency_ms": 1.0}) == ("error", None, None)
    assert extract_valid_sample(200, {"decision": "deny", "latency_ms": 0.0}) == ("zero", None, None)
    assert extract_valid_sample(
        200, {"decision": "allow", "latency_ms": 2.5, "end_to_end_ms": 3.1}
    ) == ("ok", 2.5, 3.1)


def test_lab_engine_switch_blocks_student_and_allows_lecturer():
    """#7: Chỉ giảng viên hoặc X-Lab-Admin-Key mới được đổi /api/lab/engine."""
    from api.auth import AuthContext, get_current_user

    client = TestClient(app)

    student = AuthContext(subject="sv_01", roles=["sinh_vien"], khoa="CNTT", token="t")
    app.dependency_overrides[get_current_user] = lambda: student
    try:
        with patch("api.routers.lab.db.fetch_one", return_value={"role": "sinh_vien"}):
            denied = client.post("/api/lab/engine", json={"engine": "cedar"})
        assert denied.status_code == 403

        # Admin key vẫn đổi được
        allowed_admin = client.post(
            "/api/lab/engine",
            json={"engine": "cedar"},
            headers={"X-Lab-Admin-Key": os.getenv("LAB_ADMIN_KEY", "k6-lab-admin-key")},
        )
        assert allowed_admin.status_code == 200
        assert allowed_admin.json() == {"engine": "cedar"}

        lecturer = AuthContext(subject="gv_cntt_01", roles=["giang_vien"], khoa="CNTT", token="t")
        app.dependency_overrides[get_current_user] = lambda: lecturer
        allowed_gv = client.post("/api/lab/engine", json={"engine": "opa"})
        assert allowed_gv.status_code == 200
        assert allowed_gv.json() == {"engine": "opa"}
    finally:
        app.dependency_overrides.clear()
