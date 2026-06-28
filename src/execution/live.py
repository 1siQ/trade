import logging

import ccxt

from src.execution.base import Executor
from src.exchange import to_amount_precision

logger = logging.getLogger(__name__)


class LiveExecutor(Executor):
    """Gerçek emir gönderir. Yalnızca live modda kullanılır."""

    def __init__(self, exchange: ccxt.Exchange) -> None:
        self.exchange = exchange

    def market_buy(self, symbol: str, amount: float, price_hint: float) -> float:  # noqa: ARG002
        amount = float(to_amount_precision(self.exchange, symbol, amount))
        order = self.exchange.create_market_buy_order(symbol, amount)
        fill = self._extract_fill(order)
        logger.info("[LIVE] BUY %s: miktar=%.6f, dolum=%.4f, emir_id=%s", symbol, amount, fill, order.get("id"))
        return fill

    def market_sell(self, symbol: str, amount: float, price_hint: float) -> float:  # noqa: ARG002
        amount = float(to_amount_precision(self.exchange, symbol, amount))
        order = self.exchange.create_market_sell_order(symbol, amount)
        fill = self._extract_fill(order)
        logger.info("[LIVE] SELL %s: miktar=%.6f, dolum=%.4f, emir_id=%s", symbol, amount, fill, order.get("id"))
        return fill

    def _extract_fill(self, order: dict[str, object]) -> float:
        for key in ("average", "price", "cost"):
            val = order.get(key)
            if val and float(val) > 0:
                return float(val)
        raise ValueError(f"Dolum fiyatı okunamadı: {order}")
