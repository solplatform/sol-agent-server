import os
import pathlib
import shutil
from pathlib import Path
from typing import Optional

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import SentenceTransformerEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
from app.config import get_settings
from app.core.logging import setup_logger

logger = setup_logger("solagent.rag")


class RAGEngine:
    def __init__(self):
        self.embeddings = SentenceTransformerEmbeddings(
            model_name='paraphrase-multilingual-MiniLM-L12-v2'
        )
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=800,
            chunk_overlap=150,
            separators=[
                '\n\n',    # пустые строки (заголовки разделов)
                '\n',      # новые строки
                '。',      # китайская точка
                '！？',     # китайские знаки препинания
                '…',       # многоточие
                '—',       # тире
                ' | ',     # разделитель
                ' ',       # пробел
                ''         # символ за символом
            ]
        )
        self._db_cache: dict[str, Chroma] = {}

    def _get_domain_path(self, domain_name: str) -> Path:
        domains_root = Path(__file__).resolve().parent.parent.parent / 'domains'
        domain_path = domains_root / domain_name
        if not domain_path.exists():
            raise FileNotFoundError(f'Папка домена not found: {domain_name}')
        return domain_path

    def _parse_pdf(self, pdf_path: Path) -> str:
        try:
            from pypdf import PdfReader
            reader = PdfReader(str(pdf_path))
            text = ''
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + chr(10)
            return text
        except Exception as e:
            return f'[PDF parse error: {e}]'

    def _collect_documents(self, domain_path: Path) -> list[Document]:
        documents = []
        search_dirs = [domain_path]
        docs_dir = domain_path / 'documents'
        if docs_dir.exists():
            search_dirs.append(docs_dir)
        for search_dir in search_dirs:
            for md_file in sorted(search_dir.rglob('*.md')):
                text = md_file.read_text(encoding='utf-8')
                rel_path = str(md_file.relative_to(domain_path))
                documents.append(Document(
                    page_content=text,
                    metadata={'source': rel_path}
                ))
            for pdf_file in sorted(search_dir.rglob('*.pdf')):
                text = self._parse_pdf(pdf_file)
                rel_path = str(pdf_file.relative_to(domain_path))
                documents.append(Document(
                    page_content=text,
                    metadata={'source': rel_path}
                ))
        return documents

    def load_domain(self, domain_name: str) -> Chroma:
        if domain_name in self._db_cache:
            return self._db_cache[domain_name]
        domain_path = self._get_domain_path(domain_name)
        db_path = domain_path / 'chroma_db'
        documents = self._collect_documents(domain_path)
        if not documents:
            raise FileNotFoundError(f'No files in domain: {domain_name}')
        split_docs = self.splitter.split_documents(documents)
        db = Chroma.from_documents(
            documents=split_docs,
            embedding=self.embeddings,
            persist_directory=str(db_path)
        )
        self._db_cache[domain_name] = db
        return db

    def load_domain_existing(self, domain_name: str) -> Chroma:
        if domain_name in self._db_cache:
            return self._db_cache[domain_name]
        domain_path = self._get_domain_path(domain_name)
        db_path = domain_path / 'chroma_db'
        if not db_path.exists():
            raise FileNotFoundError(f'DB not found for domain: {domain_name}')
        db = Chroma(
            persist_directory=str(db_path),
            embedding_function=self.embeddings
        )
        self._db_cache[domain_name] = db
        return db

    def reindex_domain(self, domain_name: str) -> dict:
        domain_path = self._get_domain_path(domain_name)
        db_path = domain_path / 'chroma_db'
        if db_path.exists():
            shutil.rmtree(str(db_path))
        if domain_name in self._db_cache:
            del self._db_cache[domain_name]
        try:
            documents = self._collect_documents(domain_path)
            if not documents:
                raise FileNotFoundError(f'No files in domain: {domain_name}')
            files_count = len(documents)
            split_docs = self.splitter.split_documents(documents)
            chunks_count = len(split_docs)
            db = Chroma.from_documents(
                documents=split_docs,
                embedding=self.embeddings,
                persist_directory=str(db_path)
            )
            self._db_cache[domain_name] = db
            logger.info(f"Reindexed domain '{domain_name}': {files_count} files -> {chunks_count} chunks")
            return {"domain": domain_name, "chunks": chunks_count, "files": files_count}
        except Exception as e:
            logger.error(f"Failed to reindex domain '{domain_name}': {e}")
            raise

    def invalidate(self, domain_name: str) -> None:
        """Remove domain from _db_cache. Does not touch disk."""
        if domain_name in self._db_cache:
            del self._db_cache[domain_name]

    def ask(self, domain_name: str, question: str, api_key: str, model: str = 'gpt-4o-mini', base_url: str | None = None) -> str:
        domain_path = self._get_domain_path(domain_name)
        db_path = domain_path / 'chroma_db'
        if db_path.exists():
            db = self.load_domain_existing(domain_name)
        else:
            db = self.load_domain(domain_name)
        results = db.similarity_search_with_relevance_scores(
            query=question,
            k=4
        )
        if not results:
            return 'В базе знаний не найдено результатов.'
        context_parts = []
        for doc, score in results:
            context_parts.append(
                f'[Релевантность: {score:.2f}]{chr(10)}{doc.page_content}'
            )
        context = f'{chr(10)}{chr(10)}---{chr(10)}{chr(10)}'.join(context_parts)
        
        # Определяем язык вопроса и формируем промпт
        question_lower = question.lower()
        # Простой эвристический анализ языка
        russian_markers = sum(1 for c in question if ord(c) > 0x0400 and ord(c) < 0x0500)
        english_markers = sum(1 for c in question if 'a' <= c.lower() <= 'z')
        
        if russian_markers > english_markers:
            # Русский язык
            system_prompt = (
                f'Вы — эксперт по домену {domain_name}. '
                'Отвечайте только на основе предоставленного контекста. '
                'Если в контексте нет ответа, напишите: "В предоставленной базе знаний нет информации по этому вопросу." '
                'Отвечайте на том же языке, на котором задан вопрос.'
            )
            user_message = f'Контекст из базы знаний:{chr(10)}{chr(10)}{context}{chr(10)}{chr(10)}Вопрос: {question}'
        else:
            # Английский или другой
            system_prompt = (
                f'You are a {domain_name} domain assistant. '
                'Answer only from the provided context. '
                'If the context does not contain an answer, say: "No information found in the knowledge base." '
                'Answer in the same language as the question.'
            )
            user_message = f'Context from knowledge base:{chr(10)}{chr(10)}{context}{chr(10)}{chr(10)}Question: {question}'
        
        from app.llm.client import generate_answer
        return generate_answer(
            api_key=api_key,
            model=model,
            base_url=base_url,
            system_prompt=system_prompt,
            user_message=user_message
        )
