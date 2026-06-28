# Bu gerçek bir kâr kaynağı değildir, yapı örneğidir.
# Ücret + slippage'ı geçen bir edge backtest ile kanıtlanmadan live'a geçilmez.
import pandas as pd

from src.strategies.base import Signal, Strategy


class SmaCrossStrategy(Strategy):
    """Hızlı-yavaş SMA kesişimi örnek stratejisi."""

    def __init__(self, fast: int = 10, slow: int = 30) -> None:
        if fast >= slow:
            raise ValueError(f"fast ({fast}) >= slow ({slow}) olamaz")
        self.fast = fast
        self.slow = slow

    @property
    def warmup(self) -> int:
        return self.slow + 1

    def generate(self, candles: pd.DataFrame) -> Signal:
        if len(candles) < self.warmup:
            return Signal.HOLD

        close = candles["close"]
        sma_fast = close.rolling(self.fast).mean()
        sma_slow = close.rolling(self.slow).mean()

        prev_fast, prev_slow = sma_fast.iloc[-2], sma_slow.iloc[-2]
        curr_fast, curr_slow = sma_fast.iloc[-1], sma_slow.iloc[-1]

        if prev_fast <= prev_slow and curr_fast > curr_slow:
            return Signal.BUY
        if prev_fast >= prev_slow and curr_fast < curr_slow:
            return Signal.SELL
        return Signal.HOLD
