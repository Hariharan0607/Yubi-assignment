import asyncio
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from decimal import Decimal
from src.core.models import Bond
from src.pricing.engine import value_at_yield


def _price_chunk(args):
    bonds, settle, y = args
    out = []
    for b in bonds:
        v = value_at_yield(b, settle, y)
        out.append((b.bond_id, str(v.clean_price), str(v.dirty_price), str(v.dv01)))
    return out


async def price_portfolio_async(bonds: list[Bond], settle: date, y: Decimal, workers: int,
                                chunk_size: int | None = None) -> list:
    """Chunked fan-out over a process pool (Decimal math is CPU bound, so threads would not help).
    Results are returned in input order, so output is deterministic regardless of worker count."""
    chunk_size = chunk_size or max(1, -(-len(bonds) // (workers * 4)))
    chunks = [(bonds[i:i + chunk_size], settle, y) for i in range(0, len(bonds), chunk_size)]
    loop = asyncio.get_running_loop()
    with ProcessPoolExecutor(max_workers=workers) as ex:
        parts = await asyncio.gather(*[loop.run_in_executor(ex, _price_chunk, c) for c in chunks])
    return [row for part in parts for row in part]
