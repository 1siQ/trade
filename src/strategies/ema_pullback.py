# Bu gerçek bir kâr kaynağı değildir, yapı örneğidir.
# Ücret + slippage'ı geçen bir edge backtest ile kanıtlanmadan live'a geçilmez.
import pandas as pd

from src.strategies.base import Signal, Strategy


class EmaPullbackStrategy(Strategy):
    """Trend içinde dip al stratejisi.

    Genel trend yukarı (fiyat > EMA100) iken kısa vadeli düzeltmelerde
    EMA20'ye yaklaşan fiyatı alır. RSI sağlıklı bölgede (35-60) olmalı —
    ne aşırı satım ne aşırı alım, sadece normal pullback.

    Çıkış: RSI > rsi_exit VEYA fiyat EMA50 altına düşerse.
    """

    def __init__(
        self,
        ema_fast: int = 20,
        ema_mid: int = 50,
        ema_trend: int = 100,
        rsi_period: int = 14,
        rsi_low: float = 35.0,
        rsi_high: float = 60.0,
        rsi_exit: float = 70.0,
        pullback_pct: float = 1.5,
    ) -> None:
        self.ema_fast = ema_fast
        self.ema_mid = ema_mid
        self.ema_trend = ema_trend
        self.rsi_period = rsi_period
        self.rsi_low = rsi_low
        self.rsi_high = rsi_high
        self.rsi_exit = rsi_exit
        self.pullback_pct = pullback_pct  # EMA20'ye max uzaklık (%)

    @property
    def warmup(self) -> int:
        return max(self.ema_fast, self.ema_mid, self.ema_trend, self.rsi_period) + 1

    def generate(self, candles: pd.DataFrame) -> Signal:
        if len(candles) < self.warmup:
            return Signal.HOLD

        close = candles["close"]

        ema20 = close.ewm(span=self.ema_fast, adjust=False).mean()
        ema50 = close.ewm(span=self.ema_mid, adjust=False).mean()
        ema100 = close.ewm(span=self.ema_trend, adjust=False).mean()

        delta = close.diff()
        gain = delta.where(delta > 0, 0.0).rolling(self.rsi_period).mean()
        loss = (-delta.where(delta < 0, 0.0)).rolling(self.rsi_period).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))

        curr = close.iloc[-1]
        prev = close.iloc[-2]
        curr_ema20 = ema20.iloc[-1]
        prev_ema20 = ema20.iloc[-2]
        curr_ema50 = ema50.iloc[-1]
        curr_ema100 = ema100.iloc[-1]
        curr_rsi = rsi.iloc[-1]

        # Trend şartı: genel trend yukarı + kısa trend bozulmamış
        macro_uptrend = curr > curr_ema100
        local_uptrend = curr_ema20 > curr_ema50

        # Bounce sinyali: önceki mum EMA20 altındaydı, şimdi üstüne geçti
        ema20_bounce = prev < prev_ema20 and curr > curr_ema20

        # RSI sağlıklı bölge: ne aşırı satım ne aşırı alım
        rsi_ok = self.rsi_low < curr_rsi < self.rsi_high

        # BUY: trend yukarı + EMA20'den gerçek bounce + RSI sağlıklı
        if macro_uptrend and local_uptrend and ema20_bounce and rsi_ok:
            return Signal.BUY

        # SELL: yalnızca EMA50 altına kırıldığında (trend bitti)
        # RSI exit kaldırıldı — TP/stop zaten RiskManager tarafından yönetiliyor
        if curr < curr_ema50:
            return Signal.SELL

        return Signal.HOLD
