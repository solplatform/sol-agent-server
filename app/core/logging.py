import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
_LOG_DIR = _PROJECT_ROOT / "logs"
_LOG_FILE = _LOG_DIR / "app.log"
_FORMAT = "%(asctime)s - %(levelname)s - %(message)s"


def _configure_root() -> logging.Logger:
    """Настроить корневой логгер `solagent` (консоль + файл) один раз."""
    root = logging.getLogger("solagent")
    root.setLevel(logging.DEBUG)
    # Не пробрасывать в logging.lastResort/root — иначе строки дублируются
    root.propagate = False

    if root.handlers:
        return root

    _LOG_DIR.mkdir(parents=True, exist_ok=True)
    formatter = logging.Formatter(_FORMAT)

    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    console.setFormatter(formatter)
    root.addHandler(console)

    file_handler = RotatingFileHandler(
        str(_LOG_FILE),
        maxBytes=10 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    root.addHandler(file_handler)
    return root


def setup_logger(name: str = "solagent") -> logging.Logger:
    """Вернуть логгер с единой конфигурацией.

    Handlers живут только на корневом `solagent`; дочерние логгеры
    (`solagent.rag`, `solagent.chat`, ...) пропагируют в него — без дублей.
    """
    _configure_root()
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)
    if name != "solagent":
        logger.handlers = []
        logger.propagate = True
    return logger
