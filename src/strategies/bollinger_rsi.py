# Bu gerçek bir kâr kaynağı değildir, yapı örneğidir.
# Ücret + slippage'ı geçen bir edge backtest ile kanıtlanmadan live'a geçilmez.
import pandas as pd

from src.strategies.base import Signal, Strategy


class BollingerRsiStrategy(Strategy):
    """Bollinger Bantları + RSI tabanlı ortalamaya dönüş stratejisi.

    trend_sma > 0 ise yalnızca fiyat o SMA üzerindeyken BUY sinyali üretir
    (düşüş trendinde düşen bıçak yakalamayı engeller).
    """

    def __init__(
        self,
        window: int = 20,
        dev: float = 2.0,
        rsi_period: int = 14,
        rsi_oversold: float = 30.0,
        rsi_overbought: float = 70.0,
        trend_sma: int = 200,
    ) -> None:
        self.window = window
        self.dev = dev
        self.rsi_period = rsi_period
        self.rsi_oversold = rsi_oversold
        self.rsi_overbought = rsi_overbought
        self.trend_sma = trend_sma

    @property
    def warmup(self) -> int:
        return max(self.window, self.rsi_period, self.trend_sma) + 1

    def generate(self, candles: pd.DataFrame) -> Signal:
        if len(candles) < self.warmup:
            return Signal.HOLD

        close = candles["close"]

        sma = close.rolling(self.window).mean()
        std = close.rolling(self.window).std()
        lower_band = sma - self.dev * std
        upper_band = sma + self.dev * std

        delta = close.diff()
        gain = delta.where(delta > 0, 0.0).rolling(self.rsi_period).mean()
        loss = (-delta.where(delta < 0, 0.0)).rolling(self.rsi_period).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))

        curr_close = close.iloc[-1]
        curr_rsi = rsi.iloc[-1]

        # Trend filtresi: fiyat 200 SMA altındaysa BUY yasak
        in_uptrend = True
        if self.trend_sma > 0:
            trend_ma = close.rolling(self.trend_sma).mean().iloc[-1]
            in_uptrend = curr_close > trend_ma

        # BUY: trend yukarı + fiyat alt bandın altında + RSI aşırı satım
        if in_uptrend and curr_close < lower_band.iloc[-1] and curr_rsi < self.rsi_oversold:
            return Signal.BUY

        # SELL: fiyat üst bandı aştı VEYA RSI aşırı alım bölgesinde
        if curr_close > upper_band.iloc[-1] or curr_rsi > self.rsi_overbought:
            return Signal.SELL

        return Signal.HOLD
