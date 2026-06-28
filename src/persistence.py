import json
import logging
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from src.risk import Position, RiskManager

logger = logging.getLogger(__name__)
STATE_PATH = Path("state.json")


def save_state(rm: RiskManager) -> None:
    def _serialize(obj: object) -> object:
        if isinstance(obj, datetime):
            return obj.isoformat()
        raise TypeError(f"Serileştirilemiyor: {type(obj)}")

    data = {
        "cumulative_pnl": rm.cumulative_pnl,
        "daily_loss": rm._daily_loss,
        "daily_loss_date": rm._daily_loss_date.isoformat(),
        "open_positions": [asdict(p) for p in rm.open_positions],
        "saved_at": datetime.now(timezone.utc).isoformat(),
    }
    STATE_PATH.write_text(json.dumps(data, default=_serialize, indent=2))
    logger.debug("State kaydedildi: %s", STATE_PATH)


def load_state(rm: RiskManager) -> None:
    if not STATE_PATH.exists():
        return
    try:
        data = json.loads(STATE_PATH.read_text())
        rm.cumulative_pnl = float(data.get("cumulative_pnl", 0.0))
        rm._daily_loss = float(data.get("daily_loss", 0.0))
        from datetime import date
        rm._daily_loss_date = date.fromisoformat(data.get("daily_loss_date", date.today().isoformat()))
        rm.open_positions = [
            Position(
                side=p["side"],
                entry_price=float(p["entry_price"]),
                amount=float(p["amount"]),
                stop=float(p["stop"]),
                target=float(p["target"]),
                opened_at=datetime.fromisoformat(p["opened_at"]),
                realized_pnl=float(p.get("realized_pnl", 0.0)),
            )
            for p in data.get("open_positions", [])
        ]
        logger.info(
            "State kurtarıldı: %d açık pozisyon, kümülatif PnL=%.4f",
            len(rm.open_positions), rm.cumulative_pnl,
        )
    except Exception as exc:
        logger.error("State yüklenemedi: %s", exc)
