"""Inventory transactions. Items and locations are codes such as "ITEM-0042" and "LOC-03"."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import Enum


class Kind(str, Enum):
    RECEIPT = "receipt"
    ISSUE = "issue"


@dataclass(frozen=True)
class Txn:
    id: str                 # e.g. "TX-000123"; also breaks ties on the same date
    item: str
    location: str
    on: date
    kind: Kind
    qty: Decimal            # always positive; the kind gives the direction
    unit_cost: Decimal | None = None   # receipts only

    def __post_init__(self) -> None:
        for name in ("qty", "unit_cost"):
            if isinstance(getattr(self, name), float):
                raise TypeError(f"{self.id}: {name} must not be a float")
        if self.qty <= 0:
            raise ValueError(f"{self.id}: quantity must be positive")
        if (self.kind is Kind.RECEIPT) != (self.unit_cost is not None):
            raise ValueError(f"{self.id}: a receipt needs a unit cost and an issue must not have one")
        if self.unit_cost is not None and self.unit_cost < 0:
            raise ValueError(f"{self.id}: unit cost cannot be negative")

    @property
    def key(self) -> tuple[str, str]:
        return (self.item, self.location)

    @property
    def order(self) -> tuple[date, str]:
        return (self.on, self.id)


@dataclass(frozen=True)
class Costed:
    txn_id: str
    value: Decimal          # receipt: value added; issue: cost of goods issued
    qty_after: Decimal
    value_after: Decimal
