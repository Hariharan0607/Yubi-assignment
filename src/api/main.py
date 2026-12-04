from datetime import date
from decimal import Decimal
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from src.core.models import Bond
from src.core.serialize import jsonable
from src.database.repository import InMemoryBondRepository
from src.demand.models import MODELS, compare
from src.portfolio.analytics import Holding, analyze
from src.pricing.engine import price_from_clean, value_at_yield
from src.risk.krd import key_rate_durations
from src.simulation.scenarios import run_scenario
from src.yield_curve.curve import bootstrap

app = FastAPI(title="YieldForge", version="0.2.0",
              description="Deterministic fixed-income pricing & risk. Decimals are serialized as strings.")
repo = InMemoryBondRepository()


def ok(x):
    return JSONResponse(jsonable(x))


def guard(fn):
    try:
        return fn()
    except (ValueError, KeyError) as e:
        raise HTTPException(422 if isinstance(e, ValueError) else 404, str(e))


class ParQuote(BaseModel):
    maturity_years: Decimal
    par_rate: Decimal


class CurveReq(BaseModel):
    par_quotes: list[ParQuote]
    freq: int = 2
    grid_years: list[Decimal] = [Decimal(x) for x in (1, 2, 3, 5, 7, 10, 20, 30)]


class PriceReq(BaseModel):
    bond: Bond
    settlement_date: date
    yield_to_maturity: Optional[Decimal] = None
    clean_price: Optional[Decimal] = None


class RiskReq(BaseModel):
    bond: Bond
    settlement_date: date
    par_quotes: list[ParQuote]


class ScenarioReq(BaseModel):
    bond: Bond
    settlement_date: date
    par_quotes: list[ParQuote]
    scenario: str = "bull"
    bp: Decimal = Decimal(100)


class HoldingIn(BaseModel):
    bond_id: str
    quantity: Decimal
    ytm: Decimal


class PortfolioReq(BaseModel):
    settlement_date: date
    holdings: list[HoldingIn]


class DemandReq(BaseModel):
    model: str
    a: Decimal
    b: Decimal
    base_price: Decimal
    scenario_prices: dict[str, Decimal] = {}


def _curve(quotes):
    return bootstrap([(q.maturity_years, q.par_rate) for q in quotes])


@app.get("/health")
def health():
    return {"status": "ok"}


# ---- /bonds
@app.post("/bonds")
def create_bond(b: Bond):
    try:
        return ok(repo.create(b))
    except KeyError:
        raise HTTPException(409, f"bond {b.bond_id} already exists")

@app.get("/bonds")
def search_bonds(q: Optional[str] = None, bond_type: Optional[str] = None,
                 currency: Optional[str] = None, portfolio: Optional[str] = None):
    return ok(repo.search(q, bond_type, currency, portfolio))

@app.get("/bonds/{bond_id}")
def get_bond(bond_id: str):
    return ok(guard(lambda: repo.get(bond_id)))

@app.put("/bonds/{bond_id}")
def edit_bond(bond_id: str, b: Bond):
    if b.bond_id != bond_id:
        raise HTTPException(422, "bond_id mismatch")
    return ok(guard(lambda: repo.update(b)))

@app.delete("/bonds/{bond_id}")
def delete_bond(bond_id: str):
    guard(lambda: repo.delete(bond_id))
    return {"deleted": bond_id}

class CsvReq(BaseModel):
    csv: str

@app.post("/bonds/import")
def import_bonds(r: CsvReq):
    return ok(repo.import_csv(r.csv))


# ---- /pricing
@app.post("/pricing")
def pricing(r: PriceReq):
    if r.yield_to_maturity is not None:
        return ok(guard(lambda: value_at_yield(r.bond, r.settlement_date, r.yield_to_maturity)))
    if r.clean_price is not None:
        return ok(guard(lambda: price_from_clean(r.bond, r.settlement_date, r.clean_price)))
    raise HTTPException(422, "provide yield_to_maturity or clean_price")


# ---- /yieldcurve
@app.post("/yieldcurve")
def yieldcurve(r: CurveReq):
    def build():
        c = bootstrap([(q.maturity_years, q.par_rate) for q in r.par_quotes], r.freq)
        grid = r.grid_years
        return {"pillars": [{"t": t, "zero": z} for t, z in c.pillars],
                "grid": [{"t": t, "zero": c.zero(t), "spot": c.spot(t, r.freq), "df": c.df(t),
                          "forward_1y": c.forward(t, t + 1)} for t in grid]}
    return ok(guard(build))


# ---- /risk
@app.post("/risk")
def risk(r: RiskReq):
    def go():
        curve = _curve(r.par_quotes)
        return key_rate_durations(r.bond, r.settlement_date, curve)
    return ok(guard(go))


# ---- /scenario
@app.post("/scenario")
def scenario(r: ScenarioReq):
    return ok(guard(lambda: run_scenario(r.bond, r.settlement_date, _curve(r.par_quotes), r.scenario, r.bp)))


# ---- /portfolio
@app.post("/portfolio")
def portfolio(r: PortfolioReq):
    hs = [Holding(guard(lambda h=h: repo.get(h.bond_id)), h.quantity, h.ytm) for h in r.holdings]
    return ok(guard(lambda: analyze(hs, r.settlement_date)))


# ---- /demand
@app.post("/demand")
def demand(r: DemandReq):
    if r.model not in MODELS:
        raise HTTPException(422, f"model must be one of {list(MODELS)}")
    return ok(guard(lambda: compare(MODELS[r.model](r.a, r.b), r.base_price, r.scenario_prices)))


# ---- /benchmark
@app.get("/benchmark")
def benchmark(n: int = 1000):
    from src.benchmarks.runner import run  # local import: keeps API start-up light
    if not 10 <= n <= 10000:
        raise HTTPException(422, "n must be in [10, 10000]")
    return ok(run([n], [1, 4], repeats=10))
