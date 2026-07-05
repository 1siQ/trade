import logging
import logging.handlers
from pathlib import Path


def setup_logging(level: str = "INFO") -> None:
    Path("logs").mkdir(exist_ok=True)
    fmt = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    datefmt = "%Y-%m-%d %H:%M:%S"

    root = logging.getLogger()
    root.setLevel(level)

    # Zaten handler varsa tekrar ekleme (duplicate log önleme)
    if root.handlers:
        return

    console = logging.StreamHandler()
    console.setFormatter(logging.Formatter(fmt, datefmt))
    root.addHandler(console)

    # Systemd stdout'u zaten log dosyasına yönlendiriyor.
    # Sadece systemd dışı çalışmada (geliştirme) dosya handler ekle.
    import os
    if not os.environ.get("INVOCATION_ID"):  # systemd tarafından başlatılmadıysa
        file_handler = logging.handlers.RotatingFileHandler(
            "logs/bot.log", maxBytes=10 * 1024 * 1024, backupCount=5, encoding="utf-8"
        )
        file_handler.setFormatter(logging.Formatter(fmt, datefmt))
        root.addHandler(file_handler)
