# Kripto Otomatik Alım-Satım Botu

Konfigüre edilebilir stratejilerle çalışan, üç modlu (backtest / paper / live) bir kripto spot alım-satım botu.

> **Uyarı:** Bu bir mühendislik projesidir, yatırım tavsiyesi değildir. Gerçek para kullanmadan önce backtest + uzun paper-trading ile stratejinizin gerçek bir kenarı (edge) olduğunu kanıtlayın.

---

## Kurulum

```bash
cd trading-bot
pip install -e ".[dev]"
cp .env.example .env
# .env dosyasını düzenleyerek API anahtarlarınızı ekleyin
```

## Konfigürasyon

`config/config.yaml` dosyasını düzenleyin:

```yaml
exchange_id: binance
symbol: BTC/USDT
timeframe: 1h
mode: paper          # backtest | paper | live
quote_per_trade: 100.0
stop_loss_pct: 2.0
take_profit_pct: 4.0
max_daily_loss: 50.0
```

## Çalıştırma

```bash
# Paper mod (varsayılan — sahte emir)
python scripts/run.py

# Backtest
python scripts/run.py --mode backtest

# Live mod (testnet önerilir)
# Önce .env'de I_UNDERSTAND_LIVE=true ayarlayın
python scripts/run.py --mode live --i-understand-live
```

## Güvenlik Notları

- API anahtarlarını **yalnızca** `.env` dosyasına yazın — koda veya config.yaml'a yazmayın.
- `.env` dosyası `.gitignore`'a eklidir; repoya asla commit etmeyin.
- Borsada API anahtarı oluştururken **çekim (withdrawal) yetkisini KAPALI** tutun.
- Mümkünse IP whitelist uygulayın.
- `live` modu `.env`'de `I_UNDERSTAND_LIVE=true` **ve** `--i-understand-live` bayrağı olmadan başlamaz.

## Testler

```bash
pytest
```

Testler ağ erişimi gerektirmez (borsa çağrıları mock'lanmıştır veya sahte veri kullanılır).

## Proje Yapısı

```
trading-bot/
├── config/config.yaml     # Strateji ve risk parametreleri
├── src/
│   ├── config.py          # Pydantic ayarlar + .env yükleme
│   ├── exchange.py        # ccxt sarmalayıcı
│   ├── data.py            # OHLCV çekme + cache
│   ├── strategies/        # Strateji arayüzü + SMA örneği
│   ├── risk.py            # RiskManager + Position
│   ├── execution/         # Paper / Live executor
│   ├── engine.py          # Ana döngü
│   ├── backtest.py        # Backtest runner + metrik raporu
│   └── persistence.py     # State kaydetme/yükleme
└── scripts/run.py         # CLI giriş noktası
```
