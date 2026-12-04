from datetime import date
from pathlib import Path
import pytest
from src.market_data.store import MarketDataStore

CSV = Path(__file__).resolve().parents[2] / "sample_data/par_curve.csv"


def test_curve_cached_per_date():
    s = MarketDataStore(CSV)
    a, b = s.get_curve(date(2025, 6, 2)), s.get_curve(date(2025, 6, 2))
    assert a is b and s.cache.hits == 1 and s.cache.misses == 1
    assert s.get_curve(date(2025, 5, 30)) is not a and s.dates() == [date(2025, 5, 30), date(2025, 6, 2)]


def test_unknown_date_rejected():
    with pytest.raises(ValueError):
        MarketDataStore(CSV).get_curve(date(2020, 1, 1))


def test_bad_quotes_rejected(tmp_path):
    p = tmp_path / "bad.csv"
    p.write_text("as_of,maturity_years,par_rate\n2025-06-02,1,0.04\n2025-06-02,1,0.05\n")
    with pytest.raises(ValueError):
        MarketDataStore(p)
    p.write_text("as_of,maturity_years,par_rate\n2025-06-02,-1,0.04\n")
    with pytest.raises(ValueError):
        MarketDataStore(p)
