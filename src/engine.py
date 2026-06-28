import logging
import time

import ccxt

from src.config import Mode, Settings
from src.data import fetch_ohlcv
from src.execution.base import Executor
from src.persistence import save_state
from src.risk import RiskManager
from src.strategies.base import Signal, Strategy

logger = logging.getLogger(__name__)


def run_loop(
    cfg: Settings,
    exchange: ccxt.Exchange,
    strategy: Strategy,
    risk: RiskManager,
    executor: Executor,
) -> None:
    logger.info("Bot başlatıldı — mod=%s, parite=%s, timeframe=%s", cfg.mode, cfg.symbol, cfg.timeframe)

    while True:
        try:
            _tick(cfg, exchange, strategy, risk, executor)
        except ccxt.NetworkError as exc:
            logger.warning("Ağ hatası: %s — yeniden deneniyor...", exc)
            time.sleep(10)
            continue
        except ccxt.ExchangeError as exc:
            logger.error("Borsa hatası: %s — bu adım atlanıyor.", exc)
        except Exception as exc:
            save_state(risk)
            logger.critical("Beklenmedik hata — state kaydedildi: %s", exc)
            raise

        if risk.daily_loss_limit_hit():
            logger.warning("Günlük zarar limiti aşıldı — bot duruyor.")
            _close_all(cfg.symbol, risk, executor)
            break

        time.sleep(cfg.poll_seconds)


def _tick(
    cfg: Settings,
    exchange: ccxt.Exchange,
    strategy: Strategy,
    risk: RiskManager,
    executor: Executor,
) -> None:
    candles = fetch_ohlcv(exchange, cfg.symbol, cfg.timeframe)
    current_price = float(candles["close"].iloc[-1])
    logger.debug("Güncel fiyat: %.4f", current_price)

    # 1. Açık pozisyonlar için çıkış kontrolü
    to_close = risk.check_exits(current_price)
    for pos in to_close:
        fill = executor.market_sell(cfg.symbol, pos.amount, current_price)
        risk.record_close(pos, fill)
        save_state(risk)

    # 2. Strateji sinyali
    signal = strategy.generate(candles)
    logger.info("Sinyal: %s | fiyat=%.4f | açık_poz=%d", signal, current_price, len(risk.open_positions))

    # 3. BUY sinyali
    if signal == Signal.BUY and risk.can_open():
        fill = executor.market_buy(cfg.symbol, cfg.quote_per_trade / current_price, current_price)
        risk.build_position(fill)
        save_state(risk)

    # 4. SELL sinyali — tüm açık longları kapat
    elif signal == Signal.SELL and risk.open_positions:
        for pos in list(risk.open_positions):
            fill = executor.market_sell(cfg.symbol, pos.amount, current_price)
            risk.record_close(pos, fill)
        save_state(risk)


def _close_all(symbol: str, risk: RiskManager, executor: Executor) -> None:
    for pos in list(risk.open_positions):
        try:
            ticker = {"last": pos.entry_price}  # fiyat bilinmiyorsa giriş fiyatı kullan
            fill = executor.market_sell(symbol, pos.amount, float(ticker["last"]))
            risk.record_close(pos, fill)
        except Exception as exc:
            logger.error("Kill switch satışı başarısız: %s", exc)
    save_state(risk)
    logger.info("Kill switch: tüm pozisyonlar kapatıldı.")
