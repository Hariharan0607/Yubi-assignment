"""Repository boundary. In-memory implementation; a PostgreSQL adapter implements the same methods."""
import csv, io
from typing import Optional
from src.core.models import Bond


class InMemoryBondRepository:
    def __init__(self):
        self._bonds: dict[str, Bond] = {}

    def create(self, bond: Bond) -> Bond:
        if bond.bond_id in self._bonds:
            raise KeyError(f"{bond.bond_id} exists")
        self._bonds[bond.bond_id] = bond
        return bond

    def get(self, bond_id: str) -> Bond:
        return self._bonds[bond_id]

    def update(self, bond: Bond) -> Bond:
        if bond.bond_id not in self._bonds:
            raise KeyError(bond.bond_id)
        self._bonds[bond.bond_id] = bond
        return bond

    def delete(self, bond_id: str) -> None:
        del self._bonds[bond_id]

    def search(self, q: Optional[str] = None, bond_type: Optional[str] = None,
               currency: Optional[str] = None, portfolio: Optional[str] = None) -> list[Bond]:
        out = []
        for b in sorted(self._bonds.values(), key=lambda b: b.bond_id):
            if q and q.lower() not in b.bond_id.lower():
                continue
            if bond_type and b.bond_type.value != bond_type:
                continue
            if currency and b.currency != currency:
                continue
            if portfolio and b.portfolio != portfolio:
                continue
            out.append(b)
        return out

    def import_csv(self, text: str) -> dict:
        """Row-level validation: bad rows are reported, good rows are loaded."""
        ok, errors = 0, []
        for i, row in enumerate(csv.DictReader(io.StringIO(text)), start=2):
            try:
                row = {k.strip(): (v.strip() if v else None) for k, v in row.items()}
                self.create(Bond(**{k: v for k, v in row.items() if v is not None}))
                ok += 1
            except Exception as e:
                errors.append({"line": i, "error": str(e)[:200]})
        return {"imported": ok, "errors": errors}
