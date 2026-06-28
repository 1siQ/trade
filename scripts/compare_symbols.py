"""Aynı stratejiyi farklı coinlerde karşılaştırır."""
import sys
from pathlib import Path
import time

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.backtest import run_backtest
from src.config import Settings, load_settings
from src.data import fetch_ohlcv_paginated
from src.exchange import build_exchange
from src.logging_setup import setup_logging
from src.strategies.bollinger_rsi import BollingerRsiStrategy

import argparse
parser = argparse.ArgumentParser()
parser.add_argument("--timeframe", default=None)
parser.add_argument("--days", type=int, default=90)
args = parser.parse_args()

setup_logging("WARNING")

cfg = load_settings()
if args.timeframe:
    cfg = Settings(**{**cfg.model_dump(), "timeframe": args.timeframe})
exchange = build_exchange(cfg)

SYMBOLS = ["BTC/USDT", "ETH/USDT", "SOL/USDT", "BNB/USDT", "DOGE/USDT"]
since_ms = int((time.time() - args.days * 24 * 3600) * 1000)

strat = BollingerRsiStrategy(
    window=cfg.bb_window, dev=cfg.bb_dev, rsi_period=cfg.rsi_period,
    rsi_oversold=cfg.rsi_oversold, rsi_overbought=cfg.rsi_overbought,
)

print(f"\nStrateji: Bollinger+RSI | Timeframe: {cfg.timeframe} | {args.days} gun")
print("=" * 75)
print(f"  {'Coin':<12} {'Net PnL':>10} {'Getiri':>9} {'Win%':>7} {'Islem':>7} {'Drawdown':>10}")
print("=" * 75)

for symbol in SYMBOLS:
    try:
        candles = fetch_ohlcv_paginated(exchange, symbol, cfg.timeframe, since_ms)
        r = run_backtest(
            candles=candles,
            strategy=strat,
            quote_per_trade=cfg.quote_per_trade,
            stop_loss_pct=cfg.stop_loss_pct,
            take_profit_pct=cfg.take_profit_pct,
            max_open_positions=cfg.max_open_positions,
        )
        pnl_str = f"{r.final_pnl_usdt:+.2f} USDT"
        print(f"  {symbol:<12} {pnl_str:>10} {r.total_return_pct:>+8.2f}% {r.win_rate_pct:>6.1f}% {r.trade_count:>7} {r.max_drawdown_pct:>9.2f}%")
        time.sleep(0.5)
    except Exception as e:
        print(f"  {symbol:<12} HATA: {e}")

print("=" * 75 + "\n")
