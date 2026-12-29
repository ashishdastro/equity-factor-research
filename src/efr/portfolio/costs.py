"""Trading and borrowing costs."""
from dataclasses import dataclass


@dataclass(frozen=True)
class CostModel:
    trade_bps: float = 10.0          # per unit of value traded, each way
    borrow_per_year: float = 0.005   # on the value of shorts

    def trading(self, traded: float) -> float:
        return traded * self.trade_bps / 1e4

    def borrowing(self, short_value: float) -> float:
        return short_value * self.borrow_per_year / 252
