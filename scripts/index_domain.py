#!/usr/bin/env python3
"""CLI script for domain indexing (knowledge base training).

Run from the sol-agent-server root:
    python scripts/index_domain.py --domain flexisip
    python scripts/index_domain.py --all
    python scripts/index_domain.py --domain flexisip --dry-run
    python scripts/index_domain.py --domain flexisip --api-url http://127.0.0.1:8002
    python scripts/index_domain.py --domain flexisip --skip-verify
"""

import argparse
import logging
import os
import sys
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path
from urllib.request import urlopen, Request

# Добавить корень проекта в sys.path, чтобы работали импорты из app.*
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_PROJECT_ROOT))


def _setup_domain_logger(domain_name: str) -> logging.Logger:
    """Логгер домена: пишет в domains/{name}/logs/ingest.log.

    Propagate=True: сообщения также попадают в общий logs/app.log и консоль
    (handlers корневого `solagent`), но без дублирования — своих console
    handlers у доменного логгера нет.
    """
    logger = logging.getLogger(f"solagent.ingest.{domain_name}")
    logger.setLevel(logging.DEBUG)
    logger.propagate = True

    if any(isinstance(h, RotatingFileHandler) for h in logger.handlers):
        return logger

    formatter = logging.Formatter(
        "%(asctime)s - %(levelname)s - %(message)s"
    )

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
    health_url = f"{base_url.rstrip('/')}/api/health"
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
    domain_name: str, logger: logging.Logger, base_url: str
) -> bool:
    """Make a test query to /api/chat and verify a 200 response with chunks."""
    import json as _json

    url = f"{base_url.rstrip('/')}/api/chat"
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
        if d.is_dir() and not d.name.startswith("_") and not d.name.startswith(".")
    )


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
    parser.add_argument(
        "--api-url",
        default=os.environ.get("SOLAGENT_API_URL", "http://127.0.0.1:8000"),
        help="Base URL of running API for health/post-index verification "
             "(default: env SOLAGENT_API_URL or http://127.0.0.1:8000)",
    )
    parser.add_argument(
        "--skip-verify",
        action="store_true",
        help="Index without health check and post-index verification "
             "(offline indexing)",
    )
    args = parser.parse_args()
    api_url = args.api_url.rstrip("/")

    # Глобальный логгер (единая конфигурация: консоль + logs/app.log)
    from app.core.logging import setup_logger
    global_logger = setup_logger("solagent.ingest")

    from app.rag.engine import RAGEngine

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
    service_healthy = False
    if args.dry_run or args.skip_verify:
        global_logger.info("Health check skipped (--dry-run/--skip-verify)")
    else:
        global_logger.info(f"Checking Uvicorn service health at {api_url}...")
        service_healthy = check_service_health(base_url=api_url)
        if service_healthy:
            global_logger.info("Service is healthy (200 OK on /api/health)")
        else:
            global_logger.warning(
                f"Service is NOT reachable at {api_url}! "
                "Post-index verification will FAIL. "
                "Pass --api-url or --skip-verify for offline indexing."
            )

    for domain_name in domains:
        domain_path = _PROJECT_ROOT / "domains" / domain_name

        # Проверить существование ДО создания логгера (logger создаёт
        # папку logs/ через mkdir(parents=True), что исказит результат)
        if not domain_path.exists():
            msg = f"Domain folder not found: {domain_name}"
            global_logger.error(msg)
            results_fail[domain_name] = msg
            continue

        # Локальный логгер для домена (пишет в domains/{name}/logs/ingest.log)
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

            # Реальная индексация (атомарная: см. engine.reindex_domain)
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
            if args.skip_verify:
                domain_logger.info("Verification skipped (--skip-verify)")
            elif not service_healthy:
                msg = (
                    "Post-index verification failed: service not reachable "
                    f"at {api_url}"
                )
                domain_logger.error(msg)
                results_fail[domain_name] = msg
                continue
            else:
                domain_logger.info(
                    f"Verifying reindexed domain '{domain_name}' via /api/chat..."
                )
                verify_ok = _verify_domain_query(
                    domain_name, global_logger, api_url
                )
                if verify_ok:
                    domain_logger.info(
                        f"Verification PASSED for '{domain_name}'"
                    )
                else:
                    domain_logger.error(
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
