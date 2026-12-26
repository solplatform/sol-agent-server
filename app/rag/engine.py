import re
import shutil
from pathlib import Path
from typing import Optional

from langchain_community.embeddings import SentenceTransformerEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import get_settings
from app.core.logging import setup_logger

try:
    # ChromaDB кэширует persistent-систему в процессе по пути БД
    from chromadb.api.shared_system_client import SharedSystemClient
except Exception:  # pragma: no cover
    SharedSystemClient = None  # type: ignore

logger = setup_logger("solagent.rag")

# stamp файла chroma.sqlite3 (mtime_ns, size, inode) по пути БД:
# при переиндексации без рестарта файл подменяется → сбрасываем кэш Chroma
_db_stamps: dict[str, tuple] = {}

COLLECTION_NAME = "langchain"
EMBEDDING_MODEL = "BAAI/bge-m3"
CHUNK_SIZE = 600
CHUNK_OVERLAP = 150
# cosine: bge-m3 обучена под cosine similarity, эмбеддинги нормализуются ниже
COLLECTION_METADATA = {"hnsw:space": "cosine"}
# "commands for step 12: ..." / "шаг 3 ..."
STEP_QUERY_RE = re.compile(r"(?:step|шаг)\s*(\d+)", re.IGNORECASE)
# Запрос установщика SolAgent: "shell commands 01- quickstart Docker"
INSTALLER_STEP_QUERY_RE = re.compile(
    r"(?:shell\s+commands|quickstart)\s+(\d{2})-", re.IGNORECASE
)
# Запрос команд удаления шага: "uninstall/remove/удалить ... step N"
UNINSTALL_QUERY_RE = re.compile(r"(?:uninstall|remove|удал\w*)", re.IGNORECASE)
# Вход/пароль администратора `admin` (xmobile-admin / клиент SolSIP):
# "не могу зайти под admin, логин или пароль неверные", "reset admin password",
# "вход админ". Возвращает диагностику входа + SQL-upsert пароля.
ADMIN_LOGIN_QUERY_RE = re.compile(
    r"(?:\badmin\b|\bадмин\w*)[^\n]{0,40}"
    r"(?:login|log\s*in|sign\s*in|password|passwd|credential|"
    r"логин\w*|парол\w*|вход\w*|войти|зайти|доступ\w*)"
    r"|(?:login|log\s*in|password|passwd|логин\w*|парол\w*|вход\w*|войти|зайти)"
    r"[^\n]{0,40}(?:\badmin\b|\bадмин\w*)",
    re.IGNORECASE,
)
# Детерминированные спец-запросы установщика/клиента: фиксированные файлы.
PLAN_QUERY_RE = re.compile(
    r"(?:installation\s+plan|план\s+установки|00-plan)", re.IGNORECASE
)
ABOUT_QUERY_RE = re.compile(
    r"(?:\babout\b|overview|о\s+домене|о\s+продукте|purpose\s+links)",
    re.IGNORECASE,
)
LOCALE_QUERY_RE = re.compile(r"(?:lang|locale|language)=([a-zA-Z]{2})")
CLIENT_APP_QUERY_RE = re.compile(
    r"(?:client\s+app|android\s+install|мобильн\w*\s+приложен|приглаш\w*|invit\w*)",
    re.IGNORECASE,
)
SERVER_CHECK_QUERY_RE = re.compile(
    r"(?:(?:verify|check)\s+(?:the\s+|a\s+)?(?:raised\s+|deployed\s+|installed\s+)?server)"
    r"|(?:server\s+(?:verification|check|health\s+check))"
    r"|(?:провер\w*\s+(?:поднят\w*\s+|работающ\w*\s+)?сервер)",
    re.IGNORECASE,
)
# Режим «Исследование среды»: детерминированный чек-лист 00-research.md
RESEARCH_QUERY_RE = re.compile(
    r"(?:\bresearch\b|environment\s+(?:checklist|facts|audit)"
    r"|исследовани\w*\s+сред\w*|аудит\s+сервер\w*|проверк\w*\s+окружени\w*)",
    re.IGNORECASE,
)
# Режим «Диагностика»: детерминированная карта симптомов 00-diagnostics.md
DIAGNOSTICS_QUERY_RE = re.compile(
    r"(?:\bdiagnos\w*|\btroubleshoot\w*|диагностик\w*|не\s+работает|что\s+сломано)",
    re.IGNORECASE,
)

_embeddings: Optional[SentenceTransformerEmbeddings] = None


def get_embeddings() -> SentenceTransformerEmbeddings:
    """Singleton эмбеддингов: одна копия модели bge-m3 на процесс (все домены)."""
    global _embeddings
    if _embeddings is None:
        logger.info(f"Loading embedding model {EMBEDDING_MODEL}...")
        _embeddings = SentenceTransformerEmbeddings(
            model_name=EMBEDDING_MODEL,
            encode_kwargs={"normalize_embeddings": True},
        )
    return _embeddings


def _parse_pdf(pdf_path: Path) -> Optional[str]:
    try:
        from pypdf import PdfReader
        reader = PdfReader(str(pdf_path))
        text = "\n".join((page.extract_text() or "") for page in reader.pages)
        return text
    except Exception as e:
        logger.warning(f"PDF parse error ({pdf_path.name}): {e}")
        return None


def collect_documents(domain_path: Path) -> list[Document]:
    """Собрать .md/.txt/.pdf рекурсивно (без дублей и служебных папок).

    Пропускает каталоги/файлы, начинающиеся с `_` или `.`, а также
    `chroma_db` и `logs`.
    """
    documents: list[Document] = []
    skip_dirs = {"chroma_db", "logs"}
    for pattern in ("*.md", "*.txt", "*.pdf"):
        for file_path in sorted(domain_path.rglob(pattern)):
            rel = file_path.relative_to(domain_path)
            parts = rel.parts[:-1]
            if any(p.startswith("_") or p.startswith(".") or p in skip_dirs for p in parts):
                continue
            if pattern == "*.pdf":
                text = _parse_pdf(file_path)
                if text is None:
                    continue
            else:
                text = file_path.read_text(encoding="utf-8", errors="replace")
            documents.append(Document(
                page_content=text,
                metadata={"source": str(rel)},
            ))
    return documents


class RAGEngine:
    def __init__(self):
        # Модель эмбеддингов НЕ загружается здесь — лениво через get_embeddings(),
        # чтобы dry-run и неиспользуемые домены не тратили память и время.
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
        )

    @property
    def embeddings(self) -> SentenceTransformerEmbeddings:
        return get_embeddings()

    def _get_domain_path(self, domain_name: str) -> Path:
        domains_root = Path(__file__).resolve().parent.parent.parent / 'domains'
        domain_path = domains_root / domain_name
        if not domain_path.exists():
            raise FileNotFoundError(f'Domain folder not found: {domain_name}')
        return domain_path

    def _collect_documents(self, domain_path: Path) -> list[Document]:
        return collect_documents(domain_path)

    def _build_collection(self, domain_name: str, db_path: Path) -> dict:
        domain_path = self._get_domain_path(domain_name)
        documents = self._collect_documents(domain_path)
        if not documents:
            raise FileNotFoundError(f'No files in domain: {domain_name}')
        # chunk_index/chunk_count: позиция чанка внутри файла. Нужны, чтобы
        # детерминированные источники (00-plan.md, 00-diagnostics.md, шаги) можно
        # было собирать из нескольких чанков в правильном порядке (файл может быть
        # больше CHUNK_SIZE — 600 символов больше не являются лимитом файла).
        split_docs: list[Document] = []
        for doc in documents:
            parts = self.splitter.split_documents([doc])
            chunk_count = len(parts)
            for idx, part in enumerate(parts):
                part.metadata["chunk_index"] = idx
                part.metadata["chunk_count"] = chunk_count
                split_docs.append(part)
        Chroma.from_documents(
            documents=split_docs,
            embedding=self.embeddings,
            persist_directory=str(db_path),
            collection_name=COLLECTION_NAME,
            collection_metadata=COLLECTION_METADATA,
        )
        return {"files": len(documents), "chunks": len(split_docs)}

    def reindex_domain(self, domain_name: str) -> dict:
        """Атомарная переиндексация: сборка в chroma_db.tmp -> swap.

        При любой ошибке старый индекс (`chroma_db/`) остаётся нетронутым.
        """
        domain_path = self._get_domain_path(domain_name)
        db_path = domain_path / 'chroma_db'
        tmp_path = domain_path / 'chroma_db.tmp'
        old_path = domain_path / 'chroma_db.old'

        for p in (tmp_path, old_path):
            if p.exists():
                shutil.rmtree(p, ignore_errors=True)

        logger.info(f"Reindexing domain '{domain_name}'...")
        try:
            stats = self._build_collection(domain_name, tmp_path)
        except Exception:
            shutil.rmtree(tmp_path, ignore_errors=True)
            raise

        moved_old = False
        try:
            if db_path.exists():
                db_path.rename(old_path)
                moved_old = True
            tmp_path.rename(db_path)
        except Exception:
            if moved_old and old_path.exists() and not db_path.exists():
                old_path.rename(db_path)
            shutil.rmtree(tmp_path, ignore_errors=True)
            raise
        finally:
            shutil.rmtree(old_path, ignore_errors=True)

        logger.info(
            f"Reindexed domain '{domain_name}': "
            f"{stats['files']} files -> {stats['chunks']} chunks"
        )
        return {"domain": domain_name, "chunks": stats["chunks"], "files": stats["files"]}

    def _open_collection(self, db_path: Path) -> Chroma:
        # ChromaDB 1.x кэширует System по identifier (persist_directory) в процессе.
        # После атомарной подмены chroma_db/ (reindex без рестарта) старый System
        # указывает на удалённые сегменты → "Missing metadata segment".
        # Отслеживаем stamp chroma.sqlite3 и сбрасываем кэш при его изменении.
        sqlite_path = db_path / 'chroma.sqlite3'
        key = str(db_path)
        try:
            st = sqlite_path.stat()
            stamp = (st.st_mtime_ns, st.st_size, st.st_ino)
        except OSError:
            stamp = None

        if stamp is not None and _db_stamps.get(key) != stamp:
            if SharedSystemClient is not None:
                try:
                    SharedSystemClient.clear_system_cache()
                except Exception as e:  # pragma: no cover
                    logger.warning(f"Chroma clear_system_cache failed: {e}")
            _db_stamps[key] = stamp

        return Chroma(
            persist_directory=str(db_path),
            embedding_function=self.embeddings,
            collection_name=COLLECTION_NAME,
            collection_metadata=COLLECTION_METADATA,
        )

    def _step_sources(self, domain_path: Path, step: int) -> list[str]:
        """Split-файлы шага N: `quickstart/NN-<digit>*.md` (без index/checkcommand)."""
        qs_dir = domain_path / 'quickstart'
        if not qs_dir.exists():
            return []
        sources: list[str] = []
        for p in sorted(qs_dir.glob(f"{step:02d}-*.md")):
            name = p.name
            if not re.match(rf"^{step:02d}-\d", name):
                continue  # index-файл (01-prepare.md и т.п.)
            if "checkcommand" in name:
                continue
            sources.append(f"quickstart/{name}")
        return sources

    def _uninstall_step_sources(self, domain_path: Path, step: int) -> list[str]:
        """Команды удаления шага N: `quickstart/uninstall/NN-*.md`."""
        uninstall_dir = domain_path / "quickstart" / "uninstall"
        if not uninstall_dir.exists():
            return []
        return [
            f"quickstart/uninstall/{p.name}"
            for p in sorted(uninstall_dir.glob(f"{step:02d}-*.md"))
        ]

    def _fixed_sources(self, domain_path: Path, question: str) -> list[str]:
        """Детерминированные источники для plan/about/client/research/diagnostics/admin-login."""
        if ADMIN_LOGIN_QUERY_RE.search(question):
            # Симптом/сброс пароля admin: карта диагностики (проверки) +
            # канонический SQL-upsert пароля (шаг 6). Проверяется раньше
            # DIAGNOSTICS: запрос вида "diagnostics troubleshooting admin login"
            # должен вернуть оба файла, а не только 00-diagnostics.md.
            admin_sources: list[str] = []
            if (domain_path / "00-diagnostics.md").exists():
                admin_sources.append("00-diagnostics.md")
            admin_step = domain_path / "quickstart" / "06-3b-admin-user.md"
            if admin_step.exists():
                admin_sources.append("quickstart/06-3b-admin-user.md")
            if admin_sources:
                return admin_sources
        if DIAGNOSTICS_QUERY_RE.search(question):
            if (domain_path / "00-diagnostics.md").exists():
                return ["00-diagnostics.md"]
        if RESEARCH_QUERY_RE.search(question):
            if (domain_path / "00-research.md").exists():
                return ["00-research.md"]
        if PLAN_QUERY_RE.search(question):
            if (domain_path / "00-plan.md").exists():
                return ["00-plan.md"]
        if ABOUT_QUERY_RE.search(question):
            locale_match = LOCALE_QUERY_RE.search(question)
            lang = locale_match.group(1).lower() if locale_match else "en"
            if lang != "en":
                localized = domain_path / f"00-about.{lang}.md"
                if localized.exists():
                    return [f"00-about.{lang}.md"]
            if (domain_path / "00-about.md").exists():
                return ["00-about.md"]
        if CLIENT_APP_QUERY_RE.search(question):
            client = domain_path / "quickstart" / "08-6-client-app.md"
            if client.exists():
                return ["quickstart/08-6-client-app.md"]
        if SERVER_CHECK_QUERY_RE.search(question):
            check = domain_path / "quickstart" / "08-7-server-check.md"
            if check.exists():
                return ["quickstart/08-7-server-check.md"]
        return []

    def search(self, domain_name: str, question: str, k: int = 4) -> list[dict]:
        """Поиск по базе знаний домена.

        Возвращает chunks с relevance score. Для новых коллекций используется
        cosine + нормализованные эмбеддинги (score в [-1, 1]).

        Спецслучай установщика: запрос `commands for step N` (или `шаг N`)
        возвращает ВСЕ split-файлы шага N в порядке имён (k=4 недостаточно,
        если шаг разбит на 5-11 файлов). Отключается RAG_STEP_EXPANSION=false.
        """
        domain_path = self._get_domain_path(domain_name)
        db_path = domain_path / 'chroma_db'
        if not db_path.exists():
            # Домен ещё не индексировался — собрать индекс при первом запросе
            self.reindex_domain(domain_name)

        db = self._open_collection(db_path)
        total = db._collection.count()
        if total == 0:
            return []

        step_sources: list[str] = []
        fixed_sources: list[str] = []
        settings = get_settings()
        if settings.RAG_STEP_EXPANSION:
            match = STEP_QUERY_RE.search(question) or INSTALLER_STEP_QUERY_RE.search(question)
            q_lower = question.lower()
            if match and ("command" in q_lower or "команд" in q_lower):
                if UNINSTALL_QUERY_RE.search(question):
                    step_sources = self._uninstall_step_sources(
                        domain_path, int(match.group(1))
                    )
                    if not step_sources:
                        return []
                else:
                    step_sources = self._step_sources(domain_path, int(match.group(1)))

        if not step_sources:
            fixed_sources = self._fixed_sources(domain_path, question)

        if step_sources:
            # Все чанки всех файлов шага, в порядке имён файлов и chunk_index
            # (файл шага может быть длиннее CHUNK_SIZE).
            results = db.similarity_search_with_relevance_scores(
                query=question,
                k=total,
                filter={"source": {"$in": step_sources}},
            )
            order = {src: i for i, src in enumerate(step_sources)}
            results.sort(
                key=lambda item: (
                    order.get(item[0].metadata.get("source", ""), 10**6),
                    item[0].metadata.get("chunk_index", 0),
                )
            )
        elif fixed_sources:
            # Детерминированные файлы (00-plan.md, 00-about*.md, 00-diagnostics.md,
            # 00-research.md и т.п.) возвращаются ПОЛНОСТЬЮ, даже если файл
            # разбит на несколько чанков: в порядке исходных файлов и chunk_index.
            results = db.similarity_search_with_relevance_scores(
                query=question,
                k=total,
                filter={"source": {"$in": fixed_sources}},
            )
            order = {src: i for i, src in enumerate(fixed_sources)}
            results.sort(
                key=lambda item: (
                    order.get(item[0].metadata.get("source", ""), 10**6),
                    item[0].metadata.get("chunk_index", 0),
                )
            )
        else:
            k = max(1, min(k, total))
            results = db.similarity_search_with_relevance_scores(
                query=question,
                k=k,
            )

        min_score = float(settings.RAG_MIN_SCORE or 0.0)
        bypass_min_score = bool(fixed_sources)
        chunks = []
        for doc, score in results:
            if min_score > 0 and not bypass_min_score and score < min_score:
                continue
            chunks.append({
                'text': doc.page_content,
                'source': doc.metadata.get('source', 'unknown'),
                'score': round(score, 4),
            })
        return chunks
