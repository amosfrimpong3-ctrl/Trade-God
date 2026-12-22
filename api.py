from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from open_trade_engine import OpenTradeEngine, Side

app = FastAPI(title="Open Trade API", version="0.1.0")

# Allow web/mobile clients to call the API during development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Shared in-memory simulation engine ($10,000 virtual balance)
engine = OpenTradeEngine(starting_balance=10_000.0)


class OpenPositionRequest(BaseModel):
    symbol: str = Field(..., examples=["EUR/USD"])
    side: Side = Field(..., examples=["BUY"])
    amount_usd: float = Field(..., gt=0, examples=[1000.0])
    leverage: float = Field(default=1.0, gt=0, examples=[1.0])


@app.get("/")
def health_check() -> dict:
    return {"status": "ok", "app": "Open Trade"}


@app.get("/prices")
def get_prices(tick: bool = False) -> dict:
    """Return current market prices. Pass ?tick=true to simulate a price update."""
    if tick:
        engine.tick_prices()
    return {"prices": engine.prices}


@app.get("/portfolio")
def get_portfolio() -> dict:
    """Return account summary, open positions, and trade history."""
    positions = [
        {
            "id": pos.id,
            "symbol": pos.symbol,
            "side": pos.side,
            "amount_usd": pos.amount_usd,
            "entry_price": pos.entry_price,
            "current_price": engine.prices[pos.symbol],
            "leverage": pos.leverage,
            "unrealized_pnl": round(pos.unrealized_pnl(engine.prices[pos.symbol]), 2),
            "opened_at": pos.opened_at,
        }
        for pos in engine.positions.values()
    ]
    return {
        "summary": engine.portfolio_summary(),
        "positions": positions,
        "trade_history": engine.trade_history,
    }


@app.post("/positions/open")
def open_position(req: OpenPositionRequest) -> dict:
    """Open a new demo BUY or SELL position."""
    try:
        pos = engine.open_position(
            symbol=req.symbol,
            side=req.side,
            amount_usd=req.amount_usd,
            leverage=req.leverage,
        )
        return {
            "message": "Position opened",
            "position_id": pos.id,
            "entry_price": pos.entry_price,
            "portfolio": engine.portfolio_summary(),
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/positions/{position_id}/close")
def close_position(position_id: str) -> dict:
    """Close an open demo position and realize its P&L."""
    try:
        record = engine.close_position(position_id)
        return {
            "message": "Position closed",
            "trade": record,
            "portfolio": engine.portfolio_summary(),
        }
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
