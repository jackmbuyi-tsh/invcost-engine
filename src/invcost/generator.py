"""Seeded transaction histories: codes, dates, quantities and costs only."""
import random
from datetime import date, timedelta
from decimal import Decimal

from invcost.model import Kind, Txn


def history(n: int = 1000, items: int = 20, locations: int = 3, seed: int = 1) -> list[Txn]:
    rng = random.Random(seed)
    on_hand: dict[tuple[str, str], int] = {}
    out: list[Txn] = []
    day = date(2026, 1, 1)
    for i in range(n):
        key = (f"ITEM-{rng.randrange(items):04d}", f"LOC-{rng.randrange(locations):02d}")
        have = on_hand.get(key, 0)
        if have == 0 or rng.random() < 0.45:
            q = rng.randint(1, 50)
            cost = Decimal(rng.randrange(100, 20000)).scaleb(-2)
            out.append(Txn(f"TX-{i:06d}", *key, day, Kind.RECEIPT, Decimal(q), cost))
            on_hand[key] = have + q
        else:
            q = rng.randint(1, have)
            out.append(Txn(f"TX-{i:06d}", *key, day, Kind.ISSUE, Decimal(q)))
            on_hand[key] = have - q
        if rng.random() < 0.2:
            day += timedelta(days=1)
    return out
