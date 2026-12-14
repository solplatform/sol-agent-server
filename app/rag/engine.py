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
            model_name='BAAI/bge-m3'
        )
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=600,
            chunk_overlap=150
        )
        self._db_cache: dict[str, Chroma] = {}

    def _get_domain_path(self, domain_name: str) -> Path:
        domains_root = Path(__file__).resolve().parent.parent.parent / 'domains'
        domain_path = domains_root / domain_name
        if not domain_path.exists():
            raise FileNotFoundError(f'Domain folder not found: {domain_name}')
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
        """Collect all .md and .pdf files in the domain recursively (no duplicates).

        domain_path.rglob recursively walks the domain root and all subfolders
        (including documents/), so a separate walk of docs_dir is not needed.
        """
        documents = []
        for md_file in sorted(domain_path.rglob('*.md')):
            text = md_file.read_text(encoding='utf-8')
            rel_path = str(md_file.relative_to(domain_path))
            documents.append(Document(
                page_content=text,
                metadata={'source': rel_path}
            ))
        for pdf_file in sorted(domain_path.rglob('*.pdf')):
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
            persist_directory=str(db_path),
            collection_name="langchain"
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
            embedding_function=self.embeddings,
            collection_name="langchain"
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
                persist_directory=str(db_path),
                collection_name="langchain"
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

    def search(self, domain_name: str, question: str, k: int = 4) -> list[dict]:
        """
        Search the knowledge base.
        
        Returns a list of chunks with relevance scores.
        
        NOTE: Always creates a fresh Chroma instance from disk.
        This avoids stale collection references after reindexing.
        The in-memory _db_cache holds references to old collection UUIDs
        and must NOT be used for search queries.
        """
        domain_path = self._get_domain_path(domain_name)
        db_path = domain_path / 'chroma_db'
        
        if db_path.exists():
            # Fresh instance every time — never use _db_cache for search.
            # After reindex the on-disk collection gets a new UUID;
            # a cached Chroma instance would still point to the old UUID
            # and raise "Collection does not exist" (HTTP 500).
            db = Chroma(
                persist_directory=str(db_path),
                embedding_function=self.embeddings,
                collection_name="langchain"
            )
        else:
            db = self.load_domain(domain_name)
        
        results = db.similarity_search_with_relevance_scores(
            query=question,
            k=k
        )
        
        chunks = []
        for doc, score in results:
            chunks.append({
                'text': doc.page_content,
                'source': doc.metadata.get('source', 'unknown'),
                'score': round(score, 4),
            })
        
        return chunks
