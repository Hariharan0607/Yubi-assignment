from decimal import Decimal as D
import pytest
pytest.importorskip("fastapi")
from fastapi.testclient import TestClient
from src.api.main import app, repo

c = TestClient(app)
PAR = [{"maturity_years": t, "par_rate": r} for t, r in [("0.5", "0.040"), ("1", "0.0415"), ("2", "0.043"), ("5", "0.0455"), ("10", "0.048")]]
BOND = {"bond_id": "T1", "face_value": "1000", "coupon_rate": "0.05", "issue_date": "2024-01-15", "maturity_date": "2034-01-15", "portfolio": "CORE"}


@pytest.fixture(autouse=True)
def clean():
    repo._bonds.clear()
    yield
    repo._bonds.clear()


def test_health():
    assert c.get("/health").json() == {"status": "ok"}


def test_bond_crud_search_and_errors():
    assert c.post("/bonds", json=BOND).status_code == 200
    assert c.post("/bonds", json=BOND).status_code == 409            # duplicate
    assert c.get("/bonds/T1").json()["coupon_rate"] == "0.05"          # lossless Decimal
    assert [b["bond_id"] for b in c.get("/bonds", params={"q": "t", "portfolio": "CORE"}).json()] == ["T1"]
    assert c.get("/bonds", params={"bond_type": "zero"}).json() == []
    assert c.put("/bonds/T1", json={**BOND, "coupon_rate": "0.06"}).json()["coupon_rate"] == "0.06"
    assert c.put("/bonds/OTHER", json=BOND).status_code == 422        # id mismatch
    assert c.get("/bonds/NOPE").status_code == 404
    assert c.delete("/bonds/T1").json() == {"deleted": "T1"}
    assert c.delete("/bonds/T1").status_code == 404
    assert c.post("/bonds", json={**BOND, "maturity_date": "2020-01-01"}).status_code == 422


def test_csv_import_reports_bad_rows():
    csv = open("sample_data/bonds.csv").read() + "BAD,fixed,-5,0.05,USD,2024-01-01,2025-01-01,2,X\n"
    r = c.post("/bonds/import", json={"csv": csv}).json()
    assert r["imported"] == 4 and len(r["errors"]) == 1


def test_pricing_by_yield_and_by_clean_price():
    body = {"bond": BOND, "settlement_date": "2024-01-15", "yield_to_maturity": "0.05"}
    v = c.post("/pricing", json=body).json()
    assert abs(D(v["clean_price"]) - 1000) < D("1e-9") and v["calculation_steps"] and v["cashflows"]
    y = c.post("/pricing", json={"bond": BOND, "settlement_date": "2024-01-15", "clean_price": v["clean_price"]}).json()
    assert abs(D(y["yield_to_maturity"]) - D("0.05")) < D("1e-12")
    assert c.post("/pricing", json={"bond": BOND, "settlement_date": "2024-01-15"}).status_code == 422
    assert c.post("/pricing", json={**body, "settlement_date": "2040-01-01"}).status_code == 422


def test_curve_risk_scenario_endpoints():
    cv = c.post("/yieldcurve", json={"par_quotes": PAR, "grid_years": ["1", "5"]}).json()
    assert len(cv["pillars"]) == 5 and len(cv["grid"]) == 2 and 0 < D(cv["grid"][0]["df"]) < 1
    k = c.post("/risk", json={"bond": BOND, "settlement_date": "2024-06-03", "par_quotes": PAR}).json()
    assert D(k["sum_krd"]) > 0
    s = c.post("/scenario", json={"bond": BOND, "settlement_date": "2024-06-03", "par_quotes": PAR, "scenario": "bull", "bp": "100"}).json()
    assert D(s["pct_change"]) > 0
    assert c.post("/scenario", json={"bond": BOND, "settlement_date": "2024-06-03", "par_quotes": PAR, "scenario": "nope"}).status_code == 422


def test_portfolio_and_demand_endpoints():
    c.post("/bonds", json=BOND)
    p = c.post("/portfolio", json={"settlement_date": "2024-06-03", "holdings": [{"bond_id": "T1", "quantity": "10", "ytm": "0.05"}]}).json()
    assert D(p["market_value"]) > 0 and D(p["holdings"][0]["weight"]) == 1
    assert c.post("/portfolio", json={"settlement_date": "2024-06-03", "holdings": [{"bond_id": "MISSING", "quantity": "1", "ytm": "0.05"}]}).status_code == 404
    d = c.post("/demand", json={"model": "linear", "a": "100", "b": "0.5", "base_price": "40", "scenario_prices": {"cut": "38"}}).json()
    assert D(d["cut"]["quantity"]) > D(d["base"]["quantity"])
    assert c.post("/demand", json={"model": "cubic", "a": "1", "b": "1", "base_price": "1"}).status_code == 422


def test_benchmark_endpoint_and_bounds():
    assert c.get("/benchmark", params={"n": 5}).status_code == 422
    assert "vectorized" in c.get("/benchmark", params={"n": 10}).json()
