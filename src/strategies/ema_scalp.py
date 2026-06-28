# Bu gerçek bir kâr kaynağı değildir, yapı örneğidir.
# Ücret + slippage'ı geçen bir edge backtest ile kanıtlanmadan live'a geçilmez.
import pandas as pd

from src.strategies.base import Signal, Strategy


class EmaScalpStrategy(Strategy):
    """EMA kesişimi + RSI momentum — 5m scalping için trend takip stratejisi.

    Mantık:
      BUY : Hızlı EMA yavaş EMA'yı yukarı keser VE RSI > rsi_min (momentum var)
      SELL: Hızlı EMA yavaş EMA'nın altına geçer VEYA RSI > rsi_exit (aşırı alım)
    """

    def __init__(
        self,
        ema_fast: int = 9,
        ema_slow: int = 21,
        ema_trend: int = 100,     # trend filtresi: fiyat bu EMA'nın üstündeyse long al
        rsi_period: int = 14,
        rsi_min: float = 52.0,   # BUY için minimum RSI
        rsi_exit: float = 75.0,  # RSI bu değeri geçerse kâr al
    ) -> None:
        self.ema_fast = ema_fast
        self.ema_slow = ema_slow
        self.ema_trend = ema_trend
        self.rsi_period = rsi_period
        self.rsi_min = rsi_min
        self.rsi_exit = rsi_exit

    @property
    def warmup(self) -> int:
        return max(self.ema_trend, self.rsi_period) + 2

    def generate(self, candles: pd.DataFrame) -> Signal:
        if len(candles) < self.warmup:
            return Signal.HOLD

        close = candles["close"]

        fast = close.ewm(span=self.ema_fast, adjust=False).mean()
        slow = close.ewm(span=self.ema_slow, adjust=False).mean()
        trend = close.ewm(span=self.ema_trend, adjust=False).mean()

        delta = close.diff()
        gain = delta.where(delta > 0, 0.0).ewm(span=self.rsi_period, adjust=False).mean()
        loss = (-delta.where(delta < 0, 0.0)).ewm(span=self.rsi_period, adjust=False).mean()
        rsi = 100 - (100 / (1 + gain / loss))

        curr_close = close.iloc[-1]
        prev_cross = fast.iloc[-2] - slow.iloc[-2]
        curr_cross = fast.iloc[-1] - slow.iloc[-1]
        curr_rsi = rsi.iloc[-1]

        # Trend filtresi: yalnızca fiyat 100 EMA'nın üstündeyse long gir
        trend_up = curr_close > trend.iloc[-1]

        # Yeni yukarı kesişim + RSI momentum + trend yukarı
        if prev_cross <= 0 and curr_cross > 0 and curr_rsi > self.rsi_min and trend_up:
            return Signal.BUY

        # Aşağı kesişim veya RSI aşırı alım → çık
        if curr_cross < 0 or curr_rsi > self.rsi_exit:
            return Signal.SELL

        return Signal.HOLD
