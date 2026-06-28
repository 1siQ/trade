import logging

from src.execution.base import Executor

logger = logging.getLogger(__name__)


class PaperExecutor(Executor):
    """Sahte emir: gerçek emir göndermez, price_hint'i dolum fiyatı kabul eder."""

    def __init__(self, slippage_pct: float = 0.05) -> None:
        self.slippage_pct = slippage_pct

    def market_buy(self, symbol: str, amount: float, price_hint: float) -> float:
        fill = price_hint * (1 + self.slippage_pct / 100)
        logger.info("[PAPER] BUY %s: miktar=%.6f, dolum=%.4f", symbol, amount, fill)
        return fill

    def market_sell(self, symbol: str, amount: float, price_hint: float) -> float:
        fill = price_hint * (1 - self.slippage_pct / 100)
        logger.info("[PAPER] SELL %s: miktar=%.6f, dolum=%.4f", symbol, amount, fill)
        return fill
