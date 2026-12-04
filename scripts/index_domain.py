#!/usr/bin/env python3
"""CLI-скрипт для индексации доменов (обучение базы знаний).

Запуск из корня sol_agent_backend/:
    python scripts/index_domain.py --domain flexisip
    python scripts/index_domain.py --all
    python scripts/index_domain.py --domain flexisip --dry-run
"""

import argparse
import logging
import os
import sys
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path

# Добавить корень проекта в sys.path, чтобы работали импорты из app.*
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_PROJECT_ROOT))


def _setup_domain_logger(domain_name: str) -> logging.Logger:
    """Настроить логгер для конкретного домена (console + domain log)."""
    logger = logging.getLogger(f"solagent.ingest.{domain_name}")
    logger.setLevel(logging.DEBUG)
    # Не пропагировать к solagent.ingest — у родителя свои handlers,
    # иначе сообщения дублируются (свой handler + родительский handler).
    logger.propagate = False

    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        "%(asctime)s - %(levelname)s - %(message)s"
    )

    # Консоль
    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    console.setFormatter(formatter)
    logger.addHandler(console)

    # Файл домена: domains/{name}/logs/ingest.log
    domain_path = _PROJECT_ROOT / "domains" / domain_name
    log_dir = domain_path / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    file_handler = RotatingFileHandler(
        str(log_dir / "ingest.log"),
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger


def _discover_domains() -> list[str]:
    """Вернуть список доменов — все папки в domains/ без префикса '_»."""
    domains_root = _PROJECT_ROOT / "domains"
    if not domains_root.exists():
        return []
    return sorted(
        d.name
        for d in domains_root.iterdir()
        if d.is_dir() and not d.name.startswith("_")
    )


def _isolate_loggers() -> None:
    """Отключить пропагацию на всех solagent.* логгерах кроме solagent.ingest.

    Это нужно, чтобы логгеры RAGEngine (solagent.rag), chat и т.д.
    не дублировали сообщения через иерархию логгеров.
    """
    root = logging.getLogger()
    for name, logger in root.manager.loggerDict.items():
        if isinstance(logger, logging.Logger) and name.startswith("solagent."):
            if not name.startswith("solagent.ingest"):
                logger.propagate = False
                # Убрать console-хендлеры — они только мешают в CLI
                logger.handlers = [
                    h for h in logger.handlers
                    if not isinstance(h, logging.StreamHandler)
                ]


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Индексация доменов SolAgent (обучение базы знаний)."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--domain",
        type=str,
        help="Имя одного домена для индексации",
    )
    group.add_argument(
        "--all",
        action="store_true",
        help="Индексировать все доступные домены",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Только показать план, без записи chroma_db",
    )
    args = parser.parse_args()

    # Глобальный логгер
    setup_logger = __import__("app.core.logging", fromlist=["setup_logger"]).setup_logger
    global_logger = setup_logger("solagent.ingest")

    # Импортировать RAGEngine ДО изоляции логгеров (он создаёт solagent.rag)
    from app.rag.engine import RAGEngine  # noqa: E402

    # Изолировать логгеры от иерархии solagent.*
    # (должно быть ПОСЛЕ импорта RAGEngine, чтобы solagent.rag уже существовал)
    _isolate_loggers()

    # Определить список доменов
    if args.domain:
        domains = [args.domain]
    else:
        domains = _discover_domains()
        if not domains:
            global_logger.error("Домены не найдены в папке domains/")
            return 1

    results_ok: list[str] = []
    results_fail: dict[str, str] = {}

    for domain_name in domains:
        domain_path = _PROJECT_ROOT / "domains" / domain_name

        # Проверить существование ДО создания логгера (logger создаёт
        # папку logs/ через mkdir(parents=True), что исказит результат)
        if not domain_path.exists():
            msg = f"Папка домена не найдена: {domain_name}"
            logging.getLogger(f"solagent.ingest.{domain_name}").error(msg)
            results_fail[domain_name] = msg
            continue

        # Локальный логгер для домена
        domain_logger = _setup_domain_logger(domain_name)

        try:
            engine = RAGEngine()
            docs = engine._collect_documents(domain_path)

            if args.dry_run:
                domain_logger.info(
                    f"domain={domain_name} files={len(docs)} "
                    f"(dry-run, без записи)"
                )
                results_ok.append(domain_name)
                continue

            # Реальная индексация
            t0 = time.time()
            result = engine.reindex_domain(domain_name)
            elapsed = time.time() - t0

            files = result["files"]
            chunks = result["chunks"]
            domain_logger.info(
                f"Reindexed domain '{domain_name}': "
                f"{files} files -> {chunks} chunks in {elapsed:.2f}s"
            )
            results_ok.append(domain_name)

        except Exception as e:
            msg = str(e)
            domain_logger.error(f"Failed to index '{domain_name}': {e}")
            results_fail[domain_name] = msg

    # Сводка
    global_logger.info(
        f"OK: {len(results_ok)} domains, "
        f"FAILED: {len(results_fail)} domains"
    )
    for failed_domain, reason in results_fail.items():
        global_logger.info(f"  FAILED: {failed_domain} — {reason}")

    return 1 if results_fail else 0


if __name__ == "__main__":
    sys.exit(main())
