from datetime import date
from decimal import Decimal as D

import pytest

from invcost.costing import NegativeStock, fifo, weighted_average
from invcost.generator import history
from invcost.ledger import Ledger
from invcost.model import Kind, Txn

R, I = Kind.RECEIPT, Kind.ISSUE


def tx(i, day, kind, qty, cost=None, item="ITEM-0001", loc="LOC-01"):
    return Txn(f"TX-{i:03d}", item, loc, date(2026, 1, day), kind, D(qty), None if cost is None else D(cost))


def test_validation():
    with pytest.raises(ValueError):
        tx(1, 1, R, "5")
    with pytest.raises(ValueError):
        tx(1, 1, I, "5", "2.00")
    with pytest.raises(TypeError):
        Txn("TX-1", "ITEM-1", "LOC-1", date(2026, 1, 1), R, 5.0, D("1"))


def test_fifo_takes_the_oldest_layer_first():
    r = fifo([tx(1, 1, R, "10", "2.00"), tx(2, 2, R, "10", "3.00"), tx(3, 3, I, "15")])
    assert r[-1].value == D("35.00") and r[-1].qty_after == D("5") and r[-1].value_after == D("15.00")


def test_weighted_average():
    r = weighted_average([tx(1, 1, R, "10", "2.00"), tx(2, 2, R, "10", "3.00"), tx(3, 3, I, "15")])
    assert r[-1].value == D("37.50") and r[-1].value_after == D("12.50")


def test_last_unit_takes_the_remaining_value_so_nothing_is_left_behind():
    r = weighted_average([tx(1, 1, R, "3", "1.00"), tx(2, 1, I, "1"), tx(3, 1, I, "1"), tx(4, 1, I, "1")])
    assert r[-1].qty_after == 0 and r[-1].value_after == 0


def test_negative_stock_is_refused_for_now():
    with pytest.raises(NegativeStock):
        fifo([tx(1, 1, R, "1", "1.00"), tx(2, 2, I, "2")])


@pytest.mark.parametrize("method", ["fifo", "average"])
@pytest.mark.parametrize("seed", range(3))
def test_posting_in_date_order_equals_a_full_rebuild(method, seed):
    led = Ledger(method)
    for t in history(600, items=8, locations=2, seed=seed):
        led.post(t)
    for item, loc in led.txns:
        rebuilt = led.rebuild(item, loc)
        assert {k: led.costed[k] for k in rebuilt} == rebuilt


def test_items_and_locations_are_separate():
    led = Ledger()
    led.post(tx(1, 1, R, "5", "1.00", loc="LOC-01"))
    led.post(tx(2, 1, R, "5", "9.00", loc="LOC-02"))
    assert led.post(tx(3, 2, I, "5", loc="LOC-01")).value == D("5.00")


@pytest.mark.xfail(strict=True, reason="Planned work (S2): backdated recosting. A receipt dated before an existing "
                   "issue must change that issue's cost, as a full rebuild does; the ledger costs it as the newest.")
def test_backdated_receipt_recosts_later_issues():
    led = Ledger("fifo")
    led.post(tx(1, 1, R, "10", "5.00"))
    led.post(tx(2, 10, I, "10"))
    led.post(tx(3, 20, R, "10", "6.00"))
    led.post(tx(4, 15, R, "10", "1.00"))   # entered late, dated before TX-003
    led.post(tx(5, 25, I, "5"))
    rebuilt = led.rebuild("ITEM-0001", "LOC-01")
    assert {k: led.costed[k] for k in rebuilt} == rebuilt
