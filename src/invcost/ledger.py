"""A running ledger that costs each transaction as it is posted.

Posting in date order is correct. A backdated transaction is costed against the
current stock as if it were the newest, and the transactions dated after it are not
recosted: that is the planned work (see README).
"""
from collections import defaultdict
from decimal import Decimal

from invcost.costing import METHODS, NegativeStock, _q
from invcost.model import Costed, Kind, Txn


class Ledger:
    def __init__(self, method: str = "fifo") -> None:
        if method not in METHODS:
            raise ValueError(f"unknown method {method}; use one of {sorted(METHODS)}")
        self.method = method
        self.txns: dict[tuple[str, str], list[Txn]] = defaultdict(list)
        self.costed: dict[str, Costed] = {}
        self._layers: dict[tuple[str, str], list[list[Decimal]]] = defaultdict(list)
        self._state: dict[tuple[str, str], tuple[Decimal, Decimal]] = defaultdict(lambda: (Decimal("0"), Decimal("0")))

    def post(self, t: Txn) -> Costed:
        if t.id in self.costed:
            raise ValueError(f"{t.id} is already posted")
        qty, value = self._state[t.key]
        if t.kind is Kind.RECEIPT:
            v = _q(t.qty * t.unit_cost)
            self._layers[t.key].append([t.qty, t.unit_cost])
            qty, value = qty + t.qty, value + v
        else:
            if t.qty > qty:
                raise NegativeStock(f"{t.id}: issuing {t.qty} with only {qty} on hand")
            if self.method == "average":
                v = value if t.qty == qty else _q(value * t.qty / qty)
            else:
                need, raw, layers = t.qty, Decimal("0"), self._layers[t.key]
                while need:
                    take = min(need, layers[0][0])
                    raw += take * layers[0][1]
                    layers[0][0] -= take
                    need -= take
                    if layers[0][0] == 0:
                        layers.pop(0)
                v = value if t.qty == qty else _q(raw)
            qty, value = qty - t.qty, value - v
        self._state[t.key] = (qty, value)
        self.txns[t.key].append(t)
        c = Costed(t.id, v, qty, value)
        self.costed[t.id] = c
        return c

    def rebuild(self, item: str, location: str) -> dict[str, Costed]:
        """Reference result: cost this item and location from scratch."""
        return {c.txn_id: c for c in METHODS[self.method](self.txns[(item, location)])}

    def on_hand(self, item: str, location: str) -> tuple[Decimal, Decimal]:
        return self._state[(item, location)]
