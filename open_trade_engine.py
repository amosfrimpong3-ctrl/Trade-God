
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import random
from typing import Literal
import uuid

Side = Literal["BUY", "SELL"]


@dataclass
class Position:
    id: str
    symbol: str
    side: Side
    amount_usd: float
    entry_price: float
    leverage: float = 1.0
    opened_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    @property
    def units(self) -> float:
        return (self.amount_usd * self.leverage) / self.entry_price

    def unrealized_pnl(self, current_price: float) -> float:
        if self.side == "BUY":
            return (current_price - self.entry_price) * self.units
        return (self.entry_price - current_price) * self.units


class OpenTradeEngine:
    def __init__(self, starting_balance: float = 10_000.0, seed: int | None = 42) -> None:
        self.starting_balance = starting_balance
        self.cash_balance = starting_balance
        self.rng = random.Random(seed)
        self.prices: dict[str, float] = {
            "EUR/USD": 1.1562,
            "BTC/USD": 85420.50,
            "AAPL": 247.32,
            "GBP/USD": 1.3461,
        }
        self.positions: dict[str, Position] = {}
        self.trade_history: list[dict] = []

    def tick_prices(self, volatility: float = 0.003) -> dict[str, float]:
        """Simulate a market update for demo trading."""
        for symbol, price in self.prices.items():
            pct_change = self.rng.uniform(-volatility, volatility)
            self.prices[symbol] = round(max(0.0001, price * (1 + pct_change)), 4 if "/" in symbol else 2)
        return dict(self.prices)

    def open_position(
        self,
        symbol: str,
        side: Side,
        amount_usd: float,
        leverage: float = 1.0,
    ) -> Position:
        if symbol not in self.prices:
            raise ValueError(f"Unsupported market: {symbol}")
        if amount_usd <= 0 or leverage <= 0:
            raise ValueError("Amount and leverage must be positive.")
        if amount_usd > self.cash_balance:
            raise ValueError("Insufficient virtual balance.")

        self.cash_balance -= amount_usd
        pos = Position(
            id=str(uuid.uuid4())[:8],
            symbol=symbol,
            side=side,
            amount_usd=amount_usd,
            entry_price=self.prices[symbol],
            leverage=leverage,
        )
        self.positions[pos.id] = pos
        return pos

    def close_position(self, position_id: str) -> dict:
        pos = self.positions.pop(position_id, None)
        if pos is None:
            raise KeyError(f"Position not found: {position_id}")

        exit_price = self.prices[pos.symbol]
        pnl = pos.unrealized_pnl(exit_price)
        returned_cash = max(0.0, pos.amount_usd + pnl)
        self.cash_balance += returned_cash

        record = {
            "position_id": pos.id,
            "symbol": pos.symbol,
            "side": pos.side,
            "amount_usd": pos.amount_usd,
            "entry_price": pos.entry_price,
            "exit_price": exit_price,
            "pnl": round(pnl, 2),
        }
        self.trade_history.append(record)
        return record

    def portfolio_summary(self) -> dict:
        unrealized = sum(
            pos.unrealized_pnl(self.prices[pos.symbol]) for pos in self.positions.values()
        )
        equity = self.cash_balance + unrealized
        return {
            "cash_balance": round(self.cash_balance, 2),
            "unrealized_pnl": round(unrealized, 2),
            "equity": round(equity, 2),
            "open_positions": len(self.positions),
        }


if __name__ == "__main__":
    engine = OpenTradeEngine()
    pos = engine.open_position("EUR/USD", "BUY", amount_usd=1000, leverage=1.0)
    print("Opened:", pos)

    engine.tick_prices(volatility=0.01)
    print("Summary after tick:", engine.portfolio_summary())

    closed = engine.close_position(pos.id)
    print("Closed:", closed)
    print("Final summary:", engine.portfolio_summary())
