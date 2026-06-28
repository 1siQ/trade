import logging

import ccxt

from src.config import Mode, Settings

logger = logging.getLogger(__name__)


def build_exchange(cfg: Settings) -> ccxt.Exchange:
    exchange_class: type[ccxt.Exchange] = getattr(ccxt, cfg.exchange_id)
    params: dict[str, object] = {
        "enableRateLimit": True,
        "apiKey": cfg.exchange_api_key or None,
        "secret": cfg.exchange_api_secret or None,
    }
    exchange: ccxt.Exchange = exchange_class(params)
    exchange.options["defaultType"] = "spot"
    exchange.options["fetchCurrencies"] = False

    if cfg.mode == Mode.PAPER:
        if exchange.has.get("sandbox"):
            exchange.set_sandbox_mode(True)
            logger.info("Sandbox/testnet modu aktif (paper).")
        else:
            logger.warning("%s sandbox desteklemiyor — canlı veri + sahte emir.", cfg.exchange_id)

    logger.info("Borsa bağlantısı hazır: %s", cfg.exchange_id)

    if cfg.mode == Mode.BACKTEST:
        # fetch_ohlcv içten load_markets çağırır. Binance SAPI endpoint'leri auth gerektirir.
        # markets dict'ini minimal stub ile doldurursak ccxt reload etmez, public OHLCV çalışır.
        base, quote = cfg.symbol.split("/")
        market_id = base + quote
        stub: dict[str, object] = {
            "id": market_id, "lowercaseId": market_id.lower(),
            "symbol": cfg.symbol, "base": base, "quote": quote,
            "baseId": base, "quoteId": quote,
            "type": "spot", "spot": True, "margin": False,
            "swap": False, "future": False, "option": False,
            "inverse": False, "linear": False, "contract": False,
            "settle": None, "settleId": None, "contractSize": None,
            "expiry": None, "expiryDatetime": None, "strike": None,
            "optionType": None, "active": True,
            "precision": {"amount": 8, "price": 2, "base": 8, "quote": 8},
            "limits": {
                "amount": {"min": 0.0, "max": None},
                "price": {"min": 0.0, "max": None},
                "cost": {"min": 0.0, "max": None},
                "leverage": {"min": None, "max": None},
            },
            "info": {},
        }
        exchange.markets = {cfg.symbol: stub}
        exchange.markets_by_id = {market_id: stub}
        logger.info("Backtest modu: stub market yuklendi, OHLCV public endpoint kullanilacak.")
    else:
        exchange.load_markets()
        if cfg.symbol not in exchange.markets:
            raise ValueError(f"Parite bulunamadı: {cfg.symbol}")
        logger.info("Parite doğrulandı: %s", cfg.symbol)

    return exchange


def to_amount_precision(exchange: ccxt.Exchange, symbol: str, amount: float) -> float:
    result = exchange.amount_to_precision(symbol, amount)
    return float(result)


def to_price_precision(exchange: ccxt.Exchange, symbol: str, price: float) -> float:
    result = exchange.price_to_precision(symbol, price)
    return float(result)


def get_min_amount(exchange: ccxt.Exchange, symbol: str) -> float:
    market = exchange.market(symbol)
    limits = market.get("limits", {})
    amount_limits = limits.get("amount", {})
    min_val = amount_limits.get("min")
    return float(min_val) if min_val is not None else 0.0
