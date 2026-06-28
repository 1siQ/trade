import pandas as pd
import pytest

from src.backtest import run_backtest
from src.strategies.sma_cross import SmaCrossStrategy


def _make_trending_candles(n: int = 200) -> pd.DataFrame:
    """Yukarı trend + yatay geri dönüş — deterministik veri seti."""
    import numpy as np
    rng = np.random.default_rng(42)
    base = 1000.0
    prices = [base]
    for i in range(n - 1):
        trend = 0.3 if i < n // 2 else -0.1
        prices.append(prices[-1] * (1 + trend / 100 + rng.normal(0, 0.005)))

    return pd.DataFrame({
        "ts": pd.date_range("2024-01-01", periods=n, freq="1h", tz="UTC"),
        "open": prices,
        "high": [p * 1.005 for p in prices],
        "low": [p * 0.995 for p in prices],
        "close": prices,
        "volume": [100.0] * n,
    })


def test_fees_reduce_returns():
    candles = _make_trending_candles()
    strat = SmaCrossStrategy(fast=5, slow=15)

    result_with_fees = run_backtest(
        candles=candles,
        strategy=strat,
        quote_per_trade=100.0,
        stop_loss_pct=5.0,
        take_profit_pct=10.0,
        slippage_pct=0.05,
    )
    result_no_slippage = run_backtest(
        candles=candles,
        strategy=strat,
        quote_per_trade=100.0,
        stop_loss_pct=5.0,
        take_profit_pct=10.0,
        slippage_pct=0.0,
    )

    assert result_with_fees.final_pnl_usdt <= result_no_slippage.final_pnl_usdt
    assert result_with_fees.total_fees_usdt > 0


def test_backtest_returns_metrics():
    candles = _make_trending_candles()
    strat = SmaCrossStrategy(fast=5, slow=15)
    result = run_backtest(
        candles=candles,
        strategy=strat,
        quote_per_trade=100.0,
        stop_loss_pct=5.0,
        take_profit_pct=10.0,
    )
    assert isinstance(result.total_return_pct, float)
    assert isinstance(result.max_drawdown_pct, float)
    assert result.trade_count >= 0
    assert 0 <= result.win_rate_pct <= 100


def test_no_trades_with_flat_market():
    # Düz piyasa — SMA'lar kesişmez → işlem yok
    closes = [1000.0] * 100
    candles = pd.DataFrame({
        "ts": pd.date_range("2024-01-01", periods=100, freq="1h", tz="UTC"),
        "open": closes, "high": closes, "low": closes, "close": closes,
        "volume": [1.0] * 100,
    })
    strat = SmaCrossStrategy(fast=5, slow=15)
    result = run_backtest(candles=candles, strategy=strat, quote_per_trade=100.0,
                          stop_loss_pct=2.0, take_profit_pct=4.0)
    assert result.trade_count == 0
    assert result.final_pnl_usdt == 0.0
