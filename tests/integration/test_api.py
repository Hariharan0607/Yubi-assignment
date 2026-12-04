from fastapi.testclient import TestClient
from src.api.main import app


def test_pricing_endpoint():
    r = TestClient(app).post("/pricing", json={
        "bond": {"bond_id": "X", "face_value": "1000", "coupon_rate": "0.05",
                 "issue_date": "2024-01-15", "maturity_date": "2029-01-15"},
        "settlement_date": "2024-01-15", "yield_to_maturity": "0.05"})
    assert r.status_code == 200
    assert {"clean_price", "dirty_price", "calculation_steps"} <= set(r.json())
