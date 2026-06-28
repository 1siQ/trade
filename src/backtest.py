import logging
from dataclasses import dataclass

import pandas as pd

from src.execution.paper import PaperExecutor
from src.risk import RiskManager
from src.strategies.base import Signal, Strategy

logger = logging.getLogger(__name__)

FEE_PCT = 0.1  # % — Binance taker ücreti (her iki taraf)


@dataclass
class BacktestResult:
    total_return_pct: float
    max_drawdown_pct: float
    sharpe: float
    trade_count: int
    win_rate_pct: float
    avg_trade_duration_hours: float
    total_fees_usdt: float
    final_pnl_usdt: float


def run_backtest(
    candles: pd.DataFrame,
    strategy: Strategy,
    quote_per_trade: float,
    stop_loss_pct: float,
    take_profit_pct: float,
    max_open_positions: int = 1,
    slippage_pct: float = 0.05,
    initial_capital: float = 1000.0,
) -> BacktestResult:
    risk = RiskManager(
        quote_per_trade=quote_per_trade,
        max_open_positions=max_open_positions,
        stop_loss_pct=stop_loss_pct,
        take_profit_pct=take_profit_pct,
        max_daily_loss=float("inf"),  # backtest'te günlük limit yok
    )
    executor = PaperExecutor(slippage_pct=slippage_pct)

    equity_curve: list[float] = [initial_capital]
    trades: list[dict[str, object]] = []
    total_fees = 0.0

    for i in range(len(candles)):
        window = candles.iloc[: i + 1]
        price = float(window["close"].iloc[-1])

        # Çıkış kontrolü
        to_close = risk.check_exits(price)
        for pos in to_close:
            fill = executor.market_sell("BT", pos.amount, price)
            fee = fill * pos.amount * FEE_PCT / 100
            total_fees += fee
            pnl = risk.record_close(pos, fill) - fee
            trades.append({
                "entry": pos.entry_price,
                "exit": fill,
                "pnl": pnl,
                "duration_hours": (
                    (window["ts"].iloc[-1] - pos.opened_at).total_seconds() / 3600
                    if hasattr(pos.opened_at, "tzinfo") else 0
                ),
                "win": pnl > 0,
            })

        signal = strategy.generate(window)

        if signal == Signal.BUY and risk.can_open():
            fill = executor.market_buy("BT", quote_per_trade / price, price)
            fee = fill * (quote_per_trade / price) * FEE_PCT / 100
            total_fees += fee
            pos = risk.build_position(fill)
            # Giriş zamanını muma ayarla
            pos.opened_at = window["ts"].iloc[-1]

        elif signal == Signal.SELL and risk.open_positions:
            for pos in list(risk.open_positions):
                fill = executor.market_sell("BT", pos.amount, price)
                fee = fill * pos.amount * FEE_PCT / 100
                total_fees += fee
                pnl = risk.record_close(pos, fill) - fee
                trades.append({
                    "entry": pos.entry_price,
                    "exit": fill,
                    "pnl": pnl,
                    "duration_hours": 0.0,
                    "win": pnl > 0,
                })

        equity_curve.append(initial_capital + risk.cumulative_pnl - total_fees)

    # Metrikler
    equity = pd.Series(equity_curve)
    total_return_pct = (equity.iloc[-1] / equity.iloc[0] - 1) * 100
    max_drawdown_pct = _max_drawdown(equity)
    sharpe = _sharpe(equity)
    trade_count = len(trades)
    win_rate = (sum(1 for t in trades if t["win"]) / trade_count * 100) if trade_count else 0.0
    avg_duration = (sum(float(t["duration_hours"]) for t in trades) / trade_count) if trade_count else 0.0

    return BacktestResult(
        total_return_pct=round(total_return_pct, 2),
        max_drawdown_pct=round(max_drawdown_pct, 2),
        sharpe=round(sharpe, 3),
        trade_count=trade_count,
        win_rate_pct=round(win_rate, 1),
        avg_trade_duration_hours=round(avg_duration, 1),
        total_fees_usdt=round(total_fees, 4),
        final_pnl_usdt=round(risk.cumulative_pnl - total_fees, 4),
    )


def print_report(result: BacktestResult) -> None:
    print("\n" + "=" * 50)
    print("  BACKTEST RAPORU")
    print("=" * 50)
    print(f"  Toplam Getiri   : {result.total_return_pct:+.2f}%")
    print(f"  Max Drawdown    : {result.max_drawdown_pct:.2f}%")
    print(f"  Sharpe Oranı    : {result.sharpe:.3f}")
    print(f"  İşlem Sayısı    : {result.trade_count}")
    print(f"  Kazanma Oranı   : {result.win_rate_pct:.1f}%")
    print(f"  Ort. Süre (s)   : {result.avg_trade_duration_hours:.1f}")
    print(f"  Toplam Ücret    : {result.total_fees_usdt:.4f} USDT")
    print(f"  Net PnL         : {result.final_pnl_usdt:+.4f} USDT")
    print("=" * 50 + "\n")


def _max_drawdown(equity: pd.Series) -> float:
    peak = equity.cummax()
    drawdown = (equity - peak) / peak * 100
    return float(abs(drawdown.min()))


def _sharpe(equity: pd.Series, risk_free: float = 0.0) -> float:
    returns = equity.pct_change().dropna()
    if returns.std() == 0:
        return 0.0
    return float((returns.mean() - risk_free) / returns.std() * (252**0.5))
