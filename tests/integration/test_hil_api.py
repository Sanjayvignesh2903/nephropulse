"""Integration & Clinical Safety Tests for NephroPulse FastAPI HIL Workbench."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from src.backend.database import Base, build_engine, get_db
from src.backend.main import app
from src.backend.services import seed_worklist_from_parquet


@pytest.fixture(scope="module")
def hil_client(tmp_path_factory):
    db_file = tmp_path_factory.mktemp("hil_db") / "test_hil.db"
    test_engine = build_engine(f"sqlite:///{db_file.as_posix()}")
    Base.metadata.create_all(bind=test_engine)
    TestingSessionLocal = sessionmaker(bind=test_engine, autoflush=False, autocommit=False, expire_on_commit=False)

    seed_db = TestingSessionLocal()
    try:
        seed_worklist_from_parquet(seed_db, limit=10)
    finally:
        seed_db.close()

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


class TestHILWorkbenchAPI:
    """Tests ranked worklist, KPIs, live patient registration, HIL approval & audit trail."""

    def test_health_and_metrics_endpoints(self, hil_client):
        resp = hil_client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

        metrics = hil_client.get("/api/v1/metrics/summary")
        assert metrics.status_code == 200
        m_data = metrics.json()
        assert m_data["total_patients"] == 10
        assert m_data["pending_actions"] > 0

    def test_ranked_worklist_ordered_descending(self, hil_client):
        resp = hil_client.get("/api/v1/worklist?limit=10")
        assert resp.status_code == 200
        items = resp.json()
        assert len(items) == 10
        probs = [item["xgb_risk_prob"] for item in items]
        assert probs == sorted(probs, reverse=True)
        assert any(item["pending_actions_count"] > 0 for item in items)

    def test_patient_detail_contains_shap_meds_and_kdigo_citations(self, hil_client):
        resp = hil_client.get("/api/v1/patients/NP-PT-00077")
        assert resp.status_code == 200
        data = resp.json()
        assert data["patient_id"] == "NP-PT-00077"
        assert len(data["lab_history"]) >= 4
        assert len(data["shap_explanation"]["top_risk_drivers"]) > 0
        assert len(data["citations"]) > 0
        assert len(data["actions"]) > 0
        assert isinstance(data["medications"], list)
        assert all(a["status"] == "PENDING_REVIEW" for a in data["actions"])

    def test_override_requires_reason_or_notes(self, hil_client):
        detail = hil_client.get("/api/v1/patients/NP-PT-00077").json()
        action_id = detail["actions"][0]["action_id"]

        bad_resp = hil_client.post(
            f"/api/v1/actions/{action_id}/decision",
            json={"decision": "REJECTED", "nurse_id": "RN-PRIYA-104"},
        )
        assert bad_resp.status_code == 422

    def test_nurse_hil_approval_creates_immutable_audit_log(self, hil_client):
        detail = hil_client.get("/api/v1/patients/NP-PT-00077").json()
        action_id = detail["actions"][0]["action_id"]

        decision_resp = hil_client.post(
            f"/api/v1/actions/{action_id}/decision",
            json={
                "decision": "APPROVED",
                "nurse_id": "RN-PRIYA-104",
                "notes": "Verified rapid slope; ordering repeat BMP & UACR.",
            },
        )
        assert decision_resp.status_code == 200
        dec_data = decision_resp.json()
        assert dec_data["action"]["status"] == "APPROVED"

        audit_resp = hil_client.get("/api/v1/audit?patient_id=NP-PT-00077")
        assert audit_resp.status_code == 200
        logs = audit_resp.json()
        assert len(logs) >= 1
        assert logs[0]["action_id"] == action_id
        assert logs[0]["new_status"] == "APPROVED"

    def test_custom_patient_registration_and_medication_persistence(self, hil_client):
        create_resp = hil_client.post(
            "/api/v1/patients",
            json={
                "patient_id": "NP-LIVE-TEST",
                "age": 54,
                "is_female": True,
                "bmi": 31.2,
                "has_diabetes": True,
                "has_hypertension": True,
                "active_nsaid": True,
                "labs": [
                    {"measurement_date": "2025-01-10", "serum_creatinine": 0.78, "uacr": 35.0, "systolic_bp": 145},
                    {"measurement_date": "2025-07-10", "serum_creatinine": 0.90, "uacr": 62.0, "systolic_bp": 148},
                    {"measurement_date": "2026-01-10", "serum_creatinine": 1.04, "uacr": 95.0, "systolic_bp": 152},
                ],
            },
        )
        assert create_resp.status_code == 200
        created = create_resp.json()
        assert created["is_rapid_progressor"] is True

        # Stream a new lab observation and confirm NSAID medication is preserved
        ingest_resp = hil_client.post(
            "/api/v1/ingest/lab",
            json={
                "patient_id": "NP-LIVE-TEST",
                "measurement_date": "2026-04-10",
                "serum_creatinine": 1.12,
                "uacr": 115.0,
                "systolic_bp": 154,
                "diastolic_bp": 92,
                "hba1c": 8.4,
            },
        )
        assert ingest_resp.status_code == 200
        detail = hil_client.get("/api/v1/patients/NP-LIVE-TEST").json()
        assert detail["bmi"] == 31.2
        assert any(m["category"] == "NEPHROTOXIC_NSAID" for m in detail["medications"])
        assert any("STOP-NSAID" in a["action_id"] for a in detail["actions"])
