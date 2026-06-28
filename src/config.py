from enum import Enum
from pathlib import Path

import yaml
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Mode(str, Enum):
    BACKTEST = "backtest"
    PAPER = "paper"
    LIVE = "live"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Borsa
    exchange_id: str = "binance"
    symbol: str = "BTC/USDT"
    timeframe: str = "1h"
    mode: Mode = Mode.PAPER

    # Risk
    quote_per_trade: float = Field(gt=0, default=100.0)
    max_open_positions: int = Field(ge=1, default=3)
    stop_loss_pct: float = Field(gt=0, lt=100, default=2.0)
    take_profit_pct: float = Field(gt=0, lt=100, default=4.0)
    max_daily_loss: float = Field(gt=0, default=50.0)

    # Döngü
    poll_seconds: int = Field(ge=5, default=60)
    use_testnet: bool = False

    # Strateji
    strategy: str = "sma_cross"
    sma_fast: int = Field(ge=2, default=10)
    sma_slow: int = Field(ge=3, default=30)

    # Bollinger + RSI parametreleri
    bb_window: int = Field(ge=5, default=20)
    bb_dev: float = Field(gt=0, default=2.0)
    rsi_period: int = Field(ge=2, default=14)
    rsi_oversold: float = Field(ge=1, le=49, default=30.0)
    rsi_overbought: float = Field(ge=51, le=99, default=70.0)

    # Bollinger trend filtresi
    trend_sma: int = Field(ge=0, default=200)

    # EMA Scalp parametreleri
    ema_fast: int = Field(ge=2, default=9)
    ema_slow: int = Field(ge=3, default=21)
    ema_trend: int = Field(ge=10, default=100)
    rsi_min: float = Field(ge=1, le=99, default=52.0)
    rsi_exit: float = Field(ge=1, le=99, default=75.0)

    # EMA Pullback parametreleri
    ep_ema_fast: int = Field(ge=2, default=20)
    ep_ema_mid: int = Field(ge=3, default=50)
    ep_ema_trend: int = Field(ge=10, default=100)
    ep_rsi_low: float = Field(ge=1, le=99, default=35.0)
    ep_rsi_high: float = Field(ge=1, le=99, default=60.0)
    ep_rsi_exit: float = Field(ge=1, le=99, default=70.0)
    ep_pullback_pct: float = Field(gt=0, default=1.5)

    # API anahtarları — sadece .env'den
    exchange_api_key: str = ""
    exchange_api_secret: str = ""

    # live mod onay bayrağı
    i_understand_live: bool = False

    @field_validator("sma_slow")
    @classmethod
    def slow_gt_fast(cls, v: int, info: object) -> int:  # noqa: ARG003
        return v

    def require_live_confirmation(self) -> None:
        if self.mode == Mode.LIVE and not self.i_understand_live:
            raise RuntimeError(
                "Live mod aktifleştirmek için .env dosyasında "
                "I_UNDERSTAND_LIVE=true ayarlayın veya --i-understand-live bayrağını ekleyin."
            )


def load_settings(config_path: str | Path = "config/config.yaml") -> Settings:
    path = Path(config_path)
    yaml_data: dict[str, object] = {}
    if path.exists():
        with open(path) as f:
            yaml_data = yaml.safe_load(f) or {}
    return Settings(**yaml_data)
