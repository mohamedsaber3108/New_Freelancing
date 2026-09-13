"""
Money value object for USAM.

Money is ALWAYS Decimal (never float). The public representation matches the frontend
`Money = { amount: number, currency: string }` type. Internally we keep exact Decimal.
Currencies are configuration-driven (validated against the Currency table at higher
milestones); M0 provides the value object + serialization contract.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

_TWO_PLACES = Decimal("0.01")


@dataclass(frozen=True)
class Money:
    amount: Decimal
    currency: str

    def __post_init__(self) -> None:
        if not isinstance(self.amount, Decimal):
            object.__setattr__(self, "amount", Decimal(str(self.amount)))
        object.__setattr__(self, "currency", self.currency.upper())

    def quantized(self) -> "Money":
        return Money(self.amount.quantize(_TWO_PLACES, rounding=ROUND_HALF_UP), self.currency)

    def _assert_same_currency(self, other: "Money") -> None:
        if self.currency != other.currency:
            raise ValueError(f"Currency mismatch: {self.currency} vs {other.currency}")

    def add(self, other: "Money") -> "Money":
        self._assert_same_currency(other)
        return Money(self.amount + other.amount, self.currency)

    def subtract(self, other: "Money") -> "Money":
        self._assert_same_currency(other)
        return Money(self.amount - other.amount, self.currency)

    def to_representation(self) -> dict:
        """Serialize to the frontend contract shape."""
        return {"amount": float(self.quantized().amount), "currency": self.currency}

    @classmethod
    def from_representation(cls, data: dict) -> "Money":
        return cls(Decimal(str(data["amount"])), str(data["currency"]))
