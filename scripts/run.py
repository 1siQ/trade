"""CLI giriş noktası.

Kullanım:
  python scripts/run.py                        # paper mod
  python scripts/run.py --mode backtest        # backtest
  python scripts/run.py --mode live --i-understand-live  # live (testnet önerilir)
  python scripts/run.py --config config/config.yaml
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.backtest import print_report, run_backtest
from src.config import Mode, Settings, load_settings
from src.data import fetch_ohlcv, fetch_ohlcv_paginated
from src.exchange import build_exchange
from src.execution.live import LiveExecutor
from src.execution.paper import PaperExecutor
from src.logging_setup import setup_logging
from src.persistence import load_state
from src.risk import RiskManager
from src.strategies.base import Strategy
from src.strategies.sma_cross import SmaCrossStrategy
from src.strategies.bollinger_rsi import BollingerRsiStrategy
from src.strategies.ema_scalp import EmaScalpStrategy
from src.strategies.ema_pullback import EmaPullbackStrategy
from src.engine import run_loop


def _backtest_days(timeframe: str) -> int:
    """Timeframe'e göre uygun backtest süresi (gün)."""
    mapping = {"1m": 7, "3m": 14, "5m": 30, "15m": 90, "30m": 120, "1h": 365, "4h": 365, "1d": 730}
    return mapping.get(timeframe, 90)


def _build_strategy(cfg: Settings) -> Strategy:
    if cfg.strategy == "sma_cross":
        return SmaCrossStrategy(fast=cfg.sma_fast, slow=cfg.sma_slow)
    if cfg.strategy == "bollinger_rsi":
        return BollingerRsiStrategy(
            window=cfg.bb_window,
            dev=cfg.bb_dev,
            rsi_period=cfg.rsi_period,
            rsi_oversold=cfg.rsi_oversold,
            rsi_overbought=cfg.rsi_overbought,
            trend_sma=cfg.trend_sma,
        )
    if cfg.strategy == "ema_pullback":
        return EmaPullbackStrategy(
            ema_fast=cfg.ep_ema_fast,
            ema_mid=cfg.ep_ema_mid,
            ema_trend=cfg.ep_ema_trend,
            rsi_period=cfg.rsi_period,
            rsi_low=cfg.ep_rsi_low,
            rsi_high=cfg.ep_rsi_high,
            rsi_exit=cfg.ep_rsi_exit,
            pullback_pct=cfg.ep_pullback_pct,
        )
    return EmaScalpStrategy(
        ema_fast=cfg.ema_fast,
        ema_slow=cfg.ema_slow,
        ema_trend=cfg.ema_trend,
        rsi_period=cfg.rsi_period,
        rsi_min=cfg.rsi_min,
        rsi_exit=cfg.rsi_exit,
    )


def _build_risk(cfg: Settings) -> RiskManager:
    return RiskManager(
        quote_per_trade=cfg.quote_per_trade,
        max_open_positions=cfg.max_open_positions,
        stop_loss_pct=cfg.stop_loss_pct,
        take_profit_pct=cfg.take_profit_pct,
        max_daily_loss=cfg.max_daily_loss,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Kripto Otomatik Alım-Satım Botu")
    parser.add_argument("--config", default="config/config.yaml")
    parser.add_argument("--mode", choices=["backtest", "paper", "live"])
    parser.add_argument("--strategy", choices=["sma_cross", "bollinger_rsi", "ema_scalp", "ema_pullback"])
    parser.add_argument("--i-understand-live", action="store_true")
    parser.add_argument("--log-level", default="INFO")
    args = parser.parse_args()

    setup_logging(args.log_level)

    cfg = load_settings(args.config)
    if args.mode:
        cfg = Settings(**{**cfg.model_dump(), "mode": args.mode})
    if args.strategy:
        cfg = Settings(**{**cfg.model_dump(), "strategy": args.strategy})
    if args.i_understand_live:
        cfg = Settings(**{**cfg.model_dump(), "i_understand_live": True})

    cfg.require_live_confirmation()

    strategy = _build_strategy(cfg)
    exchange = build_exchange(cfg)

    if cfg.mode == Mode.BACKTEST:
        import time
        days = _backtest_days(cfg.timeframe)
        since_ms = int((time.time() - days * 24 * 3600) * 1000)
        candles = fetch_ohlcv_paginated(exchange, cfg.symbol, cfg.timeframe, since_ms)
        result = run_backtest(
            candles=candles,
            strategy=strategy,
            quote_per_trade=cfg.quote_per_trade,
            stop_loss_pct=cfg.stop_loss_pct,
            take_profit_pct=cfg.take_profit_pct,
            max_open_positions=cfg.max_open_positions,
        )
        print_report(result)
        return

    risk = _build_risk(cfg)
    load_state(risk)

    if cfg.mode == Mode.LIVE:
        executor = LiveExecutor(exchange)
    else:
        executor = PaperExecutor()

    run_loop(cfg, exchange, strategy, risk, executor)


if __name__ == "__main__":
    main()
