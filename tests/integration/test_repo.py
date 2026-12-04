from src.database.repository import InMemoryBondRepository
from src.core.serialize import jsonable


def test_csv_import_and_search():
    repo = InMemoryBondRepository()
    text = open("sample_data/bonds.csv").read() + "BAD,fixed,-5,0.05,USD,2024-01-01,2025-01-01,2,X\n"
    r = repo.import_csv(text)
    assert r["imported"] == 4 and len(r["errors"]) == 1 and r["errors"][0]["line"] == 6
    assert [b.bond_id for b in repo.search(portfolio="CORE")] == ["UST-10Y", "UST-5Y", "ZERO-7Y"]
    assert [b.bond_id for b in repo.search(bond_type="zero")] == ["ZERO-7Y"]


def test_decimal_serialization_is_lossless():
    from decimal import Decimal
    assert jsonable({"x": Decimal("1.123456789012345678901234567890")})["x"] == "1.123456789012345678901234567890"
