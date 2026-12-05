# invcost-engine

An engine that values inventory the way an ERP does: receipts, issues, transfers between locations and landed costs all change the value of what's in stock and of what was already sold. The engine covers:
- **FIFO, weighted average and standard cost**, per item and location
- **backdated transactions**: a receipt entered today but dated last month recosts every later issue
- **landed costs**: freight and duties added after the receipt, spread over what was received
- **transfers** between locations, carrying their cost
- **negative stock**, allowed and corrected when the missing receipt arrives
- **period close**: closed months never change, and corrections post to the earliest open month

## The hard problem

Backdated recosting. A transaction dated in the past changes the cost of every later issue of that item at that location. The engine must recost only what's affected, and the result must be identical to a full rebuild from scratch, to the cent, including with negative stock and closed periods.

## Targets

- 1 million transactions across 5,000 items and 20 locations valued in under 2 minutes
- after any backdated change, incremental recosting identical to a full rebuild, to the cent
- recosting after one backdated receipt touches only the affected item and location, in under 1 second
- property tests: random histories always keep quantity and value consistent

## Plan

1. FIFO and weighted average per item and location, with a full rebuild as the reference.
2. Backdated entries with incremental recosting, proven equal to a rebuild.
3. Landed costs allocated after receipt, and transfers.
4. Negative stock, period close, PostgreSQL storage, API.
5. Standard cost with variances, scale to 1 million transactions, property-based tests.

## Stack

Python 3.12, PostgreSQL 16 for transactions and cost layers, SQLAlchemy 2, FastAPI, pydantic, pytest and hypothesis. Items and locations are codes (`ITEM-0042`, `LOC-03`), and histories are generated with seeds. No internet, GPU or Docker needed.

## Status

This is the starting scaffold.

| Area | State |
|---|---|
| Model: receipts and issues per item and location, exact Decimal (no floats) | done |
| FIFO and weighted average from scratch (the reference) | done |
| Running ledger, correct when posted in date order | done |
| Seeded history generator | done |
| CLI: `python -m invcost demo` | done |
| Backdated recosting equal to a full rebuild | planned |
| Landed costs, transfers | planned |
| Negative stock, period close, PostgreSQL storage, API | planned |
| Standard cost and variances | planned |
| 1 million transactions in under 2 minutes, property-based tests | planned |

`tests/test_invcost.py` has one test marked `xfail(strict=True)`: a receipt dated
before an existing issue doesn't change that issue's cost.

## Run

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
python -m invcost demo
```

## License

MIT, see [LICENSE](LICENSE).
