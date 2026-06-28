from abc import ABC, abstractmethod


class Executor(ABC):
    """Emir gerçekleştirme katmanı arayüzü.

    Modlar arasında yalnızca bu katman değişir.
    """

    @abstractmethod
    def market_buy(self, symbol: str, amount: float, price_hint: float) -> float:
        """Piyasa alım emri. Gerçekleşen fiyatı döner."""
        ...

    @abstractmethod
    def market_sell(self, symbol: str, amount: float, price_hint: float) -> float:
        """Piyasa satım emri. Gerçekleşen fiyatı döner."""
        ...
