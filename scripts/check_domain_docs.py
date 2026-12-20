#!/usr/bin/env python3
"""Валидатор документации доменов (RAG-контракт для установщика).

Проверяет:
- отсутствие NUL-байтов в markdown-файлах;
- отсутствие битых локальных ссылок `[...](path.md)`;
- каждый файл `domains/<name>/quickstart/*.md`:
    * ≤ 600 символов (иначе сплиттер разобьёт его на несколько чанков);
    * первая непустая строка начинается с `Шаг N:` (или `# Шаг N:`);
- `domains/<name>/00-plan.md`:
    * ≤ 600 символов (один chunk для k=1);
    * шаги пронумерованы последовательно 1..N;
    * число шагов совпадает с числом index-файлов `quickstart/NN-*.md`.

Запуск: python scripts/check_domain_docs.py
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOMAINS = ROOT / "domains"
MAX_CHARS = 600

LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
STEP_LINE_RE = re.compile(r"^#{0,3}\s*Шаг\s+\d+(?:\.\d+)?[a-z]?\s*:")
PLAN_STEP_RE = re.compile(r"^(\d+)\.\s+", re.M)
INDEX_FILE_RE = re.compile(r"^\d{2}-[a-z][a-z-]*\.md$")


def check_text_file(path: Path) -> tuple[str, list[str]]:
    errors: list[str] = []
    data = path.read_bytes()
    if b"\x00" in data:
        errors.append(f"{path}: contains NUL bytes (file corrupted)")
    return data.decode("utf-8", errors="replace"), errors


def check_links(path: Path, text: str) -> list[str]:
    errors: list[str] = []
    for target in LINK_RE.findall(text):
        t = target.strip().split("#", 1)[0]
        if not t or t.startswith(("http://", "https://", "mailto:")):
            continue
        if not (path.parent / t).resolve().exists():
            errors.append(f"{path}: broken link -> {target}")
    return errors


def is_service_path(rel: Path) -> bool:
    parts = rel.parts[:-1]
    return any(p.startswith((".", "_")) or p in {"chroma_db", "logs"} for p in parts)


def check_domain(domain_dir: Path) -> list[str]:
    errors: list[str] = []
    texts: dict[Path, str] = {}

    for md in sorted(domain_dir.rglob("*.md")):
        if is_service_path(md.relative_to(domain_dir)):
            continue
        text, errs = check_text_file(md)
        errors += errs
        errors += check_links(md, text)
        texts[md] = text

    qs_dir = domain_dir / "quickstart"
    plan = domain_dir / "00-plan.md"

    # Все 00-*.md (план, about/welcome) должны помещаться в один chunk
    for meta in sorted(domain_dir.glob("00-*.md")):
        text = texts.get(meta) or meta.read_text(encoding="utf-8")
        if len(text) > MAX_CHARS:
            errors.append(f"{meta}: {len(text)} chars > {MAX_CHARS} (must fit one chunk)")

    if plan.exists():
        text = texts.get(plan) or plan.read_text(encoding="utf-8")
        steps = [int(m.group(1)) for m in PLAN_STEP_RE.finditer(text)]
        if steps != list(range(1, len(steps) + 1)):
            errors.append(f"{plan}: steps must be sequential 1..N, got {steps}")
        if qs_dir.exists() and steps:
            indexes = sorted(
                p.name for p in qs_dir.glob("*.md") if INDEX_FILE_RE.match(p.name)
            )
            if len(indexes) != len(steps):
                errors.append(
                    f"{plan}: {len(steps)} steps vs {len(indexes)} "
                    f"quickstart index files {indexes}"
                )

    if qs_dir.exists():
        for md in sorted(qs_dir.glob("*.md")):
            text = texts.get(md) or md.read_text(encoding="utf-8")
            n = len(text)
            if n > MAX_CHARS:
                errors.append(f"{md}: {n} chars > {MAX_CHARS}")
            first = next((ln.strip() for ln in text.splitlines() if ln.strip()), "")
            if not STEP_LINE_RE.match(first):
                errors.append(
                    f"{md}: first line must start with 'Шаг N: ...', got {first[:50]!r}"
                )

        uninstall_dir = qs_dir / "uninstall"
        if uninstall_dir.exists():
            for md in sorted(uninstall_dir.glob("*.md")):
                text = texts.get(md) or md.read_text(encoding="utf-8")
                n = len(text)
                if n > MAX_CHARS:
                    errors.append(f"{md}: {n} chars > {MAX_CHARS}")
                first = next(
                    (ln.strip() for ln in text.splitlines() if ln.strip()), ""
                )
                if not STEP_LINE_RE.match(first):
                    errors.append(
                        f"{md}: first line must start with 'Шаг N: ...', "
                        f"got {first[:50]!r}"
                    )
    return errors


def main() -> int:
    if not DOMAINS.exists():
        print("domains/ not found")
        return 1

    errors: list[str] = []
    domains = sorted(
        p for p in DOMAINS.iterdir()
        if p.is_dir() and not p.name.startswith((".", "_"))
    )
    for d in domains:
        errors += check_domain(d)

    for extra in (
        ROOT / "README.md",
        ROOT / "docs" / "PROJECT.md",
        ROOT / "docs" / "DEV_TROUBLESHOOTING.md",
        DOMAINS / "README.md",
    ):
        if extra.exists():
            text, errs = check_text_file(extra)
            errors += errs
            errors += check_links(extra, text)

    if errors:
        print("Domain docs validation FAILED:")
        for e in errors:
            print(f" - {e}")
        return 1

    print(f"Domain docs OK (domains: {', '.join(d.name for d in domains) or 'none'})")
    return 0


if __name__ == "__main__":
    sys.exit(main())