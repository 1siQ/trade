import logging
from dataclasses import dataclass, field
from datetime import date, datetime, timezone

logger = logging.getLogger(__name__)


@dataclass
class Position:
    side: str  # "long"
    entry_price: float
    amount: float
    stop: float
    target: float
    opened_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    realized_pnl: float = 0.0


class RiskManager:
    def __init__(
        self,
        quote_per_trade: float,
        max_open_positions: int,
        stop_loss_pct: float,
        take_profit_pct: float,
        max_daily_loss: float,
    ) -> None:
        self.quote_per_trade = quote_per_trade
        self.max_open_positions = max_open_positions
        self.stop_loss_pct = stop_loss_pct
        self.take_profit_pct = take_profit_pct
        self.max_daily_loss = max_daily_loss

        self.open_positions: list[Position] = []
        self._daily_loss: float = 0.0
        self._daily_loss_date: date = date.today()
        self.cumulative_pnl: float = 0.0

    def _reset_daily_if_needed(self) -> None:
        today = date.today()
        if today != self._daily_loss_date:
            self._daily_loss = 0.0
            self._daily_loss_date = today

    def can_open(self) -> bool:
        self._reset_daily_if_needed()
        if self._daily_loss >= self.max_daily_loss:
            logger.warning("Günlük zarar limiti aşıldı (%.2f >= %.2f). Yeni pozisyon açılmıyor.", self._daily_loss, self.max_daily_loss)
            return False
        if len(self.open_positions) >= self.max_open_positions:
            logger.info("Maksimum açık pozisyon sayısına ulaşıldı (%d).", self.max_open_positions)
            return False
        return True

    def build_position(self, fill_price: float) -> Position:
        amount = self.quote_per_trade / fill_price
        stop = fill_price * (1 - self.stop_loss_pct / 100)
        target = fill_price * (1 + self.take_profit_pct / 100)
        pos = Position(side="long", entry_price=fill_price, amount=amount, stop=stop, target=target)
        self.open_positions.append(pos)
        logger.info("Pozisyon açıldı: giriş=%.4f, stop=%.4f, hedef=%.4f, miktar=%.6f", fill_price, stop, target, amount)
        return pos

    def check_exits(self, current_price: float) -> list[Position]:
        """Stop veya hedefe değen pozisyonları döner."""
        to_close: list[Position] = []
        for pos in self.open_positions:
            if current_price <= pos.stop:
                logger.info("Stop tetiklendi: fiyat=%.4f, stop=%.4f", current_price, pos.stop)
                to_close.append(pos)
            elif current_price >= pos.target:
                logger.info("Hedef tetiklendi: fiyat=%.4f, hedef=%.4f", current_price, pos.target)
                to_close.append(pos)
        return to_close

    def record_close(self, pos: Position, exit_price: float) -> float:
        pnl = (exit_price - pos.entry_price) * pos.amount
        pos.realized_pnl = pnl
        self.cumulative_pnl += pnl
        if pnl < 0:
            self._daily_loss += abs(pnl)
        self.open_positions.remove(pos)
        logger.info(
            "Pozisyon kapatıldı: giriş=%.4f, çıkış=%.4f, PnL=%.4f USDT, kümülatif=%.4f USDT",
            pos.entry_price, exit_price, pnl, self.cumulative_pnl,
        )
        return pnl

    def daily_loss_limit_hit(self) -> bool:
        self._reset_daily_if_needed()
        return self._daily_loss >= self.max_daily_loss
