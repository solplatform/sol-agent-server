# Dev-окружение (домашняя машина) — Диагностика 500 ChromaDB

> **Исторический документ (снимок на 2026-12-13).** Актуальное состояние кода и
> архитектуры — в [PROJECT.md](PROJECT.md). Часть фактов ниже уже изменилась:
> `start-dev.sh` больше не содержит `--reload`; in-memory кэш Chroma (`_db_cache`)
> упразднён (`search()` всегда открывает свежий `Chroma`); UUID коллекции меняется
> при каждой переиндексации. Персональные данные заменены на плейсхолдеры.

**Дата диагностики:** 2026-12-13
**Машина:** `<dev-machine>` (`<dev-lan-ip>`)
**Цель:** Зафиксировать факты для диагностики периодических 500 (ChromaDB collection not found)

---

## 1. Как запущен uvicorn

### Фактическая команда запуска (текущий процесс, PID 331383):
```
uvicorn app.main:app --host 0.0.0.0 --port 8000
```
- Запущен через systemd user-сервис: `sol-agent.service`
- **Без `--reload`** (текущий процесс)
- Рабочая директория: `/home/<user>/Projects/sol-agent-server` (подтверждено через `/proc/331383/cwd`)
- Python: `/home/<user>/Projects/sol-agent-server/.venv/bin/python3`

### start-dev.sh (скрипт для ручного запуска, на момент диагностики):
```bash
#!/bin/bash
source .venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
- **Содержал `--reload`** на момент диагностики; сейчас `--reload` убран из `start-dev.sh`
  (рестарты сбрасывают прогретую модель эмбеддингов и рвут запросы)

### systemd service (факт из journalctl):
- `restart counter is at 65` — сервис перезапускался 65 раз
- 13 дек 09:37: `address already in use` — конфликт при перезапуске (старый процесс не успел освободить порт)
- После сбоя — автоперезапуск через 5 секунд

### Memory:
- RSS: ~2.4 GiB (15.1% от 15 GiB total)
- OOM-kill: **не обнаружен** (`dmesg -T | grep -i oom` — пусто)
- Swap: 2.3 GiB использовано из 15 GiB

---

## 2. Как создаётся ChromaDB

### Файл: `app/rag/engine.py` (состояние на 2026-12-13; сейчас структура изменена — см. PROJECT.md)

### `load_domain()` — создание новой коллекции (строки 71-86):
```python
def load_domain(self, domain_name: str) -> Chroma:
    ...
    db_path = domain_path / 'chroma_db'
    ...
    db = Chroma.from_documents(
        documents=split_docs,
        embedding=self.embeddings,
        persist_directory=str(db_path)
    )
    # collection_name НЕ передан — используется значение по умолчанию ("default")
```

### `load_domain_existing()` — загрузка существующей коллекции (строки 88-101):
```python
def load_domain_existing(self, domain_name: str) -> Chroma:
    ...
    db = Chroma(
        persist_directory=str(db_path),
        embedding_function=self.embeddings,
        collection_name="langchain"  # <-- ЯВНО передано "langchain"
    )
```

### `search()` — точка входа (строки 134-159):
```python
def search(self, domain_name: str, question: str, k: int = 4) -> list[dict]:
    domain_path = self._get_domain_path(domain_name)
    db_path = domain_path / 'chroma_db'
    if db_path.exists():
        db = self.load_domain_existing(domain_name)  # <-- всегда вызывает load_domain_existing
    else:
        db = self.load_domain(domain_name)
```

### Кэш:
- `_db_cache: dict[str, Chroma]` в `RAGEngine` (инстанс)
- `_rag_cache: dict[str, RAGEngine]` в `chat.py` (модульный уровень)
- Оба — in-memory, **не переживают перезапуск процесса**

### Path:
- `db_path = domain_path / 'chroma_db'`
- `domain_path = Path(__file__).resolve().parent.parent.parent / 'domains' / domain_name`
- `Path(__file__).resolve()` → абсолютный путь
- **Path абсолютный** — проблема не в относительном пути

---

## 3. Логи uvicorn — ошибки ChromaDB

### Файл логов: `logs/app.log`

### Ключевые ошибки (13 дек):
```
2026-12-13 09:15:15,960 - ERROR - RAG error: Error getting collection: Collection [d404d5de-21bf-400c-8427-9df47d3df974] does not exist.
2026-12-13 09:18:47,562 - ERROR - RAG error: Error getting collection: Collection [d404d5de-21bf-400c-8427-9df47d3df974] does not exist.
2026-12-13 09:19:05,130 - ERROR - RAG error: Error getting collection: Collection [d404d5de-21bf-400c-8427-9df47d3df974] does not exist.
```

### После рестарта (09:37) — ошибок нет:
```
2026-12-13 09:39:13,154 - INFO - Chat request: domain=flexisip, question=test...
2026-12-13 09:39:23 - LangChainDeprecationWarning: The class `Chroma` was deprecated...
2026-12-13 09:39:24 - INFO: 127.0.0.1:41662 - "POST /api/chat HTTP/1.1" 200 OK
```

### История рестартов (journalctl):
```
дек 13 09:37:33 sol-agent.service: Scheduled restart job, restart counter is at 64.
дек 13 09:37:34 ... error while attempting to bind on address ('0.0.0.0', 8000): address already in use
дек 13 09:37:34 sol-agent.service: Failed with result 'exit-code'.
дек 13 09:37:39 sol-agent.service: Scheduled restart job, restart counter is at 65.
дек 13 09:37:40 ... Uvicorn running on http://0.0.0.0:8000
```

---

## 4. Health check

### Локально (127.0.0.1:8000):
```
curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8000/api/health
→ 200
```

### Тело ответа:
```json
{"status": "ok"}
```

### С сервера (`<dev-lan-ip>:8000`):
- Не проверялось (нет SSH на домашнюю машину из терминала)
- nginx на сервере проксирует на `<dev-lan-ip>:8000`

---

## 5. ChromaDB на диске

### Путь: `/home/<user>/Projects/sol-agent-server/domains/flexisip/chroma_db/`
```
41876201-3c11-4bd7-aad2-8e54771fcd91/   ← коллекция на диске (UUID, ДО переиндексации)
chroma.sqlite3                            ← метаданные
```

### Содержимое коллекции:
```
data_level0.bin  (423 KB)
header.bin       (100 bytes)
length.bin       (400 bytes)
link_lists.bin   (0 bytes)
```

### Расхождение UUID:
- На диске (до переиндексации): `41876201-3c11-4bd7-aad2-8e54771fcd91` (создано `Chroma.from_documents()` с `collection_name="default"`)
- В ошибке: `d404d5de-21bf-400c-8427-9df47d3df974`
- **Разные UUID** — коллекция с UUID `d404d5de...` не существует
- **После переиндексации** UUID на диске: `a34559e3-79a2-47dd-ae10-af0e11747206` (коллекция `langchain`; UUID меняется при каждой переиндексации — это историческое значение)

---

## 6. Disk

```
Файл.система          Размер  Использовано  Дост  Использовано%  Cмонтировано в
/dev/nvme0n1p6        257G    116G          128G  48%            /
/home/<user>/.Private   257G    116G          128G  48%            /home/<user>
```
- Диск не заполнен (48%)

---

## 7. Сеть

- nginx на сервере → `<dev-lan-ip>:8000`
- Фронтенд обращается с `<client-ip>` (видно в логах uvicorn)
- Порт 8000 слушается на `0.0.0.0`

---

## Вывод: почему 500 периодические на dev

### Корневая причина: mismatch collection_name

1. `Chroma.from_documents()` создаёт коллекцию с именем по умолчанию (`"default"`)
2. `load_domain_existing()` ищет коллекцию с именем `"langchain"` (явно передано)
3. При первом запросе после старта: `search()` → `db_path.exists()` → `load_domain_existing()` → ошибка (коллекции "langchain" нет)
4. **НО**: если `load_domain()` вызывался ранее и коллекция "default" создана, кэш `_db_cache` содержит ссылку на неё — следующие запросы работают через кэш
5. При **перезапуске процесса** (systemd restart, crash, manual stop/start) — кэш сбрасывается
6. Следующий запрос после рестарта → `load_domain_existing()` → ищет "langchain" → не находит → **500**

### Почему периодически:
- Кэш работает пока процесс жив
- При каждом рестарте (systemd restart counter: 65) — кэш очищается
- После рестарта первый запрос на `search()` идёт через `load_domain_existing()` (т.к. `chroma_db/` уже существует на диске) → ошибка
- Если вручную вызвать `reindex_domain()` → `load_domain()` → создаёт коллекцию "default" → кэширует → работает

### Влияние `--reload`:
- При запуске через `start-dev.sh` с `--reload` — uvicorn перезапускается при любом изменении файлов в проекте
- Это приводит к частым рестартам и, соответственно, к частым 500 после каждого рестарта
- Текущий процесс запущен **без** `--reload` (через systemd); на момент диагностики `start-dev.sh` содержал `--reload` (сейчас убран)

### Факторы, НЕ являющиеся причиной:
- ~~OOM~~ — не обнаружен
- ~~Относительный path~~ — path абсолютный (`Path(__file__).resolve()`)
- ~~Диск заполнен~~ — 48%
- ~~Network~~ — health 200, запросы проходят

---

## Решение

### Проблема: mismatch `collection_name`

`Chroma.from_documents()` создавал коллекцию с именем по умолчанию `"default"`, а `load_domain_existing()` искал `"langchain"`. После каждого рестарта процесса первый запрос шёл через `load_domain_existing()` → коллекция не найдена → **500**.

### Фикс в `app/rag/engine.py`:

1. **`load_domain()`** (строка 80-84): добавлен `collection_name="langchain"` в `Chroma.from_documents()`
2. **`reindex_domain()`** (строка 117-121): добавлен `collection_name="langchain"` в `Chroma.from_documents()`
3. **`load_domain_existing()`** (строка 95-99): `collection_name="langchain"` уже был — оставлен

### Переиндексация:
```
python scripts/index_domain.py --domain flexisip
→ 8 files -> 137 chunks in 120.95s
```

### Проверка sqlite3:
```
SELECT name, id FROM collections;
→ name=langchain  id=a34559e3-79a2-47dd-ae10-af0e11747206
```

### Тест после рестарта:
```
curl -X POST http://127.0.0.1:8000/api/chat -d '{"domain":"flexisip","question":"test","k":1}'
→ HTTP_CODE: 200
→ chunks: 1 результат (installation.md, score: 0.2448)
```

**Результат: 500 устранены. Первый запрос после рестарта возвращает 200.**

### Примечание:
- На момент диагностики `start-dev.sh` содержал `--reload`; сейчас `--reload` убран — рестарты сбрасывают прогретую модель эмбеддингов и рвут запросы. Для продакшена использовать systemd без `--reload`.
- `reindex_domain()` сейчас делает атомарную переиндексацию: сборка в `chroma_db.tmp/` → swap → удаление старого `chroma_db/` (при ошибке старый индекс остаётся).
