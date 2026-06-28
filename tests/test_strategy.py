import pandas as pd
import pytest

from src.strategies.base import Signal
from src.strategies.sma_cross import SmaCrossStrategy


def _make_candles(closes: list[float]) -> pd.DataFrame:
    return pd.DataFrame({
        "ts": pd.date_range("2024-01-01", periods=len(closes), freq="1h", tz="UTC"),
        "open": closes,
        "high": closes,
        "low": closes,
        "close": closes,
        "volume": [1.0] * len(closes),
    })


def test_hold_during_warmup():
    strat = SmaCrossStrategy(fast=3, slow=5)
    candles = _make_candles([100.0] * 5)  # warmup = 6 (slow+1)
    assert strat.generate(candles) == Signal.HOLD


def test_buy_signal_on_golden_cross():
    strat = SmaCrossStrategy(fast=3, slow=5)
    # 5 düz mum + ani yükseliş → fast SMA slow SMA'yı ilk kez geçer
    closes = [100.0] * 5 + [200.0]
    candles = _make_candles(closes)
    signal = strat.generate(candles)
    assert signal == Signal.BUY


def test_sell_signal_on_death_cross():
    strat = SmaCrossStrategy(fast=3, slow=5)
    # 5 yüksek mum + ani düşüş → fast SMA slow SMA'nın altına iner
    closes = [200.0] * 5 + [100.0]
    candles = _make_candles(closes)
    signal = strat.generate(candles)
    assert signal == Signal.SELL


def test_hold_when_no_cross():
    strat = SmaCrossStrategy(fast=3, slow=5)
    closes = [100.0] * 10
    candles = _make_candles(closes)
    assert strat.generate(candles) == Signal.HOLD


def test_invalid_fast_slow_raises():
    with pytest.raises(ValueError):
        SmaCrossStrategy(fast=10, slow=5)
