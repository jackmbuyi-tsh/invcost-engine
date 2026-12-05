import argparse
import time
from decimal import Decimal

from invcost.generator import history
from invcost.ledger import Ledger


def main() -> None:
    p = argparse.ArgumentParser(prog="invcost")
    d = p.add_subparsers(dest="cmd", required=True).add_parser("demo", help="post a generated history in date order")
    d.add_argument("--txns", type=int, default=100_000)
    d.add_argument("--method", choices=["fifo", "average"], default="fifo")
    d.add_argument("--seed", type=int, default=1)
    a = p.parse_args()
    txns = history(a.txns, items=500, locations=5, seed=a.seed)
    led = Ledger(a.method)
    t = time.perf_counter()
    for tx in txns:
        led.post(tx)
    took = time.perf_counter() - t
    total = sum((led.on_hand(*k)[1] for k in led.txns), Decimal("0"))
    print(f"{len(txns)} transactions ({a.method}) posted in {took:.2f}s; stock value {total}")


if __name__ == "__main__":
    main()
