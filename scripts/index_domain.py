#!/usr/bin/env python3
"""CLI script for domain indexing (knowledge base training).

Run from the sol_agent_backend root:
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
from urllib.request import urlopen, Request
from urllib.error import URLError

# Добавить корень проекта в sys.path, чтобы работали импорты из app.*
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_PROJECT_ROOT))


def _setup_domain_logger(domain_name: str) -> logging.Logger:
    """Set up logger for a specific domain (console + domain log file)."""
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


def check_service_health(
    base_url: str = "http://127.0.0.1:8000",
    retries: int = 3,
    delay: float = 2.0,
) -> bool:
    """Check that the Uvicorn service is alive via /api/health.

    Returns True on first successful 200 response, False after all retries.
    """
    health_url = f"{base_url}/api/health"
    for attempt in range(1, retries + 1):
        try:
            req = Request(health_url, method="GET")
            with urlopen(req, timeout=5) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            pass
        if attempt < retries:
            time.sleep(delay)
    return False


def _verify_domain_query(
    domain_name: str, logger: logging.Logger
) -> bool:
    """Make a test query to /api/chat and verify a 200 response with chunks."""
    import json as _json
    from urllib.parse import quote

    url = "http://127.0.0.1:8000/api/chat"
    payload = _json.dumps({
        "domain": domain_name,
        "question": "test",
        "k": 1,
    }).encode("utf-8")

    req = Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(req, timeout=30) as resp:
            if resp.status != 200:
                logger.error(
                    f"  /api/chat returned HTTP {resp.status}"
                )
                return False
            body = resp.read().decode("utf-8")
            data = _json.loads(body)
            chunks = data.get("chunks", [])
            if not chunks:
                logger.error(
                    f"  /api/chat returned 200 but chunks=[] (empty)"
                )
                return False
            logger.info(
                f"  /api/chat → 200, chunks={len(chunks)}, "
                f"first_source={chunks[0].get('source', 'N/A')}"
            )
            return True
    except Exception as e:
        logger.error(f"  /api/chat request failed: {e}")
        return False


def _discover_domains() -> list[str]:
    """Return list of domains — all folders in domains/ excluding '_' prefix."""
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
        description="SolAgent domain indexing (knowledge base training)."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--domain",
        type=str,
        help="Name of a single domain to index",
    )
    group.add_argument(
        "--all",
        action="store_true",
        help="Index all available domains",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show plan only, without writing chroma_db",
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
            global_logger.error("No domains found in domains/ folder")
            return 1

    results_ok: list[str] = []
    results_fail: dict[str, str] = {}

    # --- Предварительная проверка сервиса ---
    global_logger.info("Checking Uvicorn service health...")
    service_healthy = check_service_health()
    if service_healthy:
        global_logger.info("Service is healthy (200 OK on /api/health)")
    else:
        global_logger.warning(
            "Service is NOT reachable! "
            "Indexing will proceed, but post-index verification will fail."
        )

    for domain_name in domains:
        domain_path = _PROJECT_ROOT / "domains" / domain_name

        # Проверить существование ДО создания логгера (logger создаёт
        # папку logs/ через mkdir(parents=True), что исказит результат)
        if not domain_path.exists():
            msg = f"Domain folder not found: {domain_name}"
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
                    f"(dry-run, no write)"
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

            # --- Пост-индексная проверка: тестовый запрос к /api/chat ---
            if service_healthy:
                domain_logger.info(
                    f"Verifying reindexed domain '{domain_name}' via /api/chat..."
                )
                verify_ok = _verify_domain_query(
                    domain_name, global_logger
                )
                if verify_ok:
                    domain_logger.info(
                        f"Verification PASSED for '{domain_name}'"
                    )
                else:
                    domain_logger.warning(
                        f"Verification FAILED for '{domain_name}' — "
                        f"service returned non-200 or empty result"
                    )
                    results_fail[domain_name] = (
                        "Post-index verification failed: "
                        "/api/chat returned non-200 or empty"
                    )
                    continue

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
        global_logger.info(f"  FAILED: {failed_domain} - {reason}")

    return 1 if results_fail else 0


if __name__ == "__main__":
    sys.exit(main())
