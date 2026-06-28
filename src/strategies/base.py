from abc import ABC, abstractmethod
from enum import Enum

import pandas as pd


class Signal(str, Enum):
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"


class Strategy(ABC):
    """Tüm stratejilerin uygulaması gereken arayüz.

    Kural: generate() içinde borsa çağrısı, emir veya fiyat tarafı OLAMAZ.
    Yalnızca candles DataFrame'ini okur ve Signal döner.
    """

    @property
    @abstractmethod
    def warmup(self) -> int:
        """Strateji için gereken minimum mum sayısı."""
        ...

    @abstractmethod
    def generate(self, candles: pd.DataFrame) -> Signal:
        """Sinyal üret. Yeterli veri yoksa HOLD döndür."""
        ...
