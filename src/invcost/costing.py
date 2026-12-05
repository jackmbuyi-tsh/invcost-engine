"""FIFO and weighted average, computed from scratch for one item and location.

This full rebuild is the reference: any incremental recosting must give exactly
the same results.
"""
from collections import deque
from decimal import Decimal, ROUND_HALF_UP

from invcost.model import Costed, Kind, Txn

CENT = Decimal("0.01")


class NegativeStock(ValueError):
    pass


def _q(x: Decimal) -> Decimal:
    return x.quantize(CENT, rounding=ROUND_HALF_UP)


def fifo(txns: list[Txn]) -> list[Costed]:
    layers: deque[list[Decimal]] = deque()   # [qty, unit_cost]
    qty = value = Decimal("0")
    out = []
    for t in sorted(txns, key=lambda t: t.order):
        if t.kind is Kind.RECEIPT:
            layers.append([t.qty, t.unit_cost])
            v = _q(t.qty * t.unit_cost)
            qty += t.qty
            value += v
        else:
            if t.qty > qty:
                raise NegativeStock(f"{t.id}: issuing {t.qty} of {t.item} at {t.location} with only {qty} on hand")
            need, v = t.qty, Decimal("0")
            while need:
                take = min(need, layers[0][0])
                v += take * layers[0][1]
                layers[0][0] -= take
                need -= take
                if layers[0][0] == 0:
                    layers.popleft()
            v = _q(v) if qty != t.qty else value   # the last unit takes whatever value is left
            qty -= t.qty
            value -= v
        out.append(Costed(t.id, v, qty, value))
    return out


def weighted_average(txns: list[Txn]) -> list[Costed]:
    qty = value = Decimal("0")
    out = []
    for t in sorted(txns, key=lambda t: t.order):
        if t.kind is Kind.RECEIPT:
            v = _q(t.qty * t.unit_cost)
            qty += t.qty
            value += v
        else:
            if t.qty > qty:
                raise NegativeStock(f"{t.id}: issuing {t.qty} of {t.item} at {t.location} with only {qty} on hand")
            v = value if t.qty == qty else _q(value * t.qty / qty)
            qty -= t.qty
            value -= v
        out.append(Costed(t.id, v, qty, value))
    return out


METHODS = {"fifo": fifo, "average": weighted_average}
