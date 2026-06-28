"""İki stratejiyi aynı veri üzerinde karşılaştırır."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.backtest import BacktestResult, print_report, run_backtest
from src.config import load_settings
from src.data import fetch_ohlcv_paginated
from src.exchange import build_exchange
from src.logging_setup import setup_logging
from src.strategies.bollinger_rsi import BollingerRsiStrategy
from src.strategies.sma_cross import SmaCrossStrategy

setup_logging("WARNING")  # sadece uyarılar — karşılaştırma çıktısı temiz olsun

cfg = load_settings()
exchange = build_exchange(cfg)

import time
since_ms = int((time.time() - 365 * 24 * 3600) * 1000)
candles = fetch_ohlcv_paginated(exchange, cfg.symbol, cfg.timeframe, since_ms)

print(f"\nVeri: {len(candles)} mum | {candles['ts'].iloc[0].date()} - {candles['ts'].iloc[-1].date()}")

strategies = {
    "SMA Cross (10/30)": SmaCrossStrategy(fast=cfg.sma_fast, slow=cfg.sma_slow),
    "Bollinger+RSI (20/2.0/14)": BollingerRsiStrategy(
        window=cfg.bb_window, dev=cfg.bb_dev, rsi_period=cfg.rsi_period,
        rsi_oversold=cfg.rsi_oversold, rsi_overbought=cfg.rsi_overbought,
    ),
}

results: dict[str, BacktestResult] = {}
for name, strat in strategies.items():
    results[name] = run_backtest(
        candles=candles,
        strategy=strat,
        quote_per_trade=cfg.quote_per_trade,
        stop_loss_pct=cfg.stop_loss_pct,
        take_profit_pct=cfg.take_profit_pct,
        max_open_positions=cfg.max_open_positions,
    )

# Karşılaştırma tablosu
print("\n" + "=" * 65)
print(f"  {'Metrik':<25} {'SMA Cross':>16} {'Bollinger+RSI':>16}")
print("=" * 65)
r1, r2 = results["SMA Cross (10/30)"], results["Bollinger+RSI (20/2.0/14)"]
rows = [
    ("Toplam Getiri (%)", f"{r1.total_return_pct:+.2f}%", f"{r2.total_return_pct:+.2f}%"),
    ("Max Drawdown (%)", f"{r1.max_drawdown_pct:.2f}%", f"{r2.max_drawdown_pct:.2f}%"),
    ("Sharpe Oranı", f"{r1.sharpe:.3f}", f"{r2.sharpe:.3f}"),
    ("İşlem Sayısı", str(r1.trade_count), str(r2.trade_count)),
    ("Kazanma Oranı (%)", f"{r1.win_rate_pct:.1f}%", f"{r2.win_rate_pct:.1f}%"),
    ("Ort. Süre (saat)", f"{r1.avg_trade_duration_hours:.1f}", f"{r2.avg_trade_duration_hours:.1f}"),
    ("Toplam Ücret (USDT)", f"{r1.total_fees_usdt:.4f}", f"{r2.total_fees_usdt:.4f}"),
    ("Net PnL (USDT)", f"{r1.final_pnl_usdt:+.4f}", f"{r2.final_pnl_usdt:+.4f}"),
]
for label, v1, v2 in rows:
    print(f"  {label:<25} {v1:>16} {v2:>16}")
print("=" * 65 + "\n")
