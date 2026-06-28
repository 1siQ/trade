import logging
import time
from pathlib import Path

import ccxt
import pandas as pd

logger = logging.getLogger(__name__)

CACHE_DIR = Path("data/cache")
OHLCV_COLUMNS = ["ts", "open", "high", "low", "close", "volume"]


def fetch_ohlcv(
    exchange: ccxt.Exchange,
    symbol: str,
    timeframe: str,
    limit: int = 500,
) -> pd.DataFrame:
    raw = exchange.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
    df = _to_dataframe(raw)
    _check_gaps(df, timeframe)
    return df


def fetch_ohlcv_paginated(
    exchange: ccxt.Exchange,
    symbol: str,
    timeframe: str,
    since_ms: int,
    until_ms: int | None = None,
    page_size: int = 1000,
) -> pd.DataFrame:
    """Backtest için tarihsel veriyi sayfalayarak çeker ve diske cache'ler."""
    cache_key = f"{symbol.replace('/', '_')}_{timeframe}_{since_ms}.parquet"
    cache_path = CACHE_DIR / cache_key

    if cache_path.exists():
        logger.info("Cache'den yükleniyor: %s", cache_path)
        return pd.read_parquet(cache_path)

    frames: list[pd.DataFrame] = []
    cursor = since_ms

    while True:
        raw = exchange.fetch_ohlcv(symbol, timeframe=timeframe, since=cursor, limit=page_size)
        if not raw:
            break
        chunk = _to_dataframe(raw)
        frames.append(chunk)
        last_ts = int(chunk["ts"].iloc[-1].timestamp() * 1000)
        if until_ms and last_ts >= until_ms:
            break
        if len(raw) < page_size:
            break
        cursor = last_ts + 1
        time.sleep(exchange.rateLimit / 1000)

    if not frames:
        return pd.DataFrame(columns=OHLCV_COLUMNS)

    df = pd.concat(frames).drop_duplicates("ts").sort_values("ts").reset_index(drop=True)

    if until_ms:
        cutoff = pd.Timestamp(until_ms, unit="ms", tz="UTC")
        df = df[df["ts"] <= cutoff]

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    df.to_parquet(cache_path, index=False)
    logger.info("Cache'e yazıldı: %s (%d mum)", cache_path, len(df))

    _check_gaps(df, timeframe)
    return df


def _to_dataframe(raw: list[list[float | int]]) -> pd.DataFrame:
    df = pd.DataFrame(raw, columns=OHLCV_COLUMNS)
    df["ts"] = pd.to_datetime(df["ts"], unit="ms", utc=True)
    return df


def _check_gaps(df: pd.DataFrame, timeframe: str) -> None:
    if len(df) < 2:
        return
    expected_delta = _timeframe_to_timedelta(timeframe)
    if expected_delta is None:
        return
    diffs = df["ts"].diff().iloc[1:]
    gaps = diffs[diffs > expected_delta * 1.5]
    if not gaps.empty:
        logger.warning("%d aralıklı mum tespit edildi: %s", len(gaps), gaps.index.tolist())


def _timeframe_to_timedelta(timeframe: str) -> pd.Timedelta | None:
    mapping = {
        "1m": "1min", "3m": "3min", "5m": "5min", "15m": "15min", "30m": "30min",
        "1h": "1h", "2h": "2h", "4h": "4h", "6h": "6h", "8h": "8h", "12h": "12h",
        "1d": "1D", "3d": "3D", "1w": "7D",
    }
    key = mapping.get(timeframe)
    return pd.Timedelta(key) if key else None
