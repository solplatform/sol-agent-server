"""
SolAgent Backend — тонкий сервер для RAG retrieval.

Monkey-patch для pysqlite3 (ChromaDB требует sqlite3).
"""
import importlib
import sys

# ChromaDB требует pysqlite3, но в некоторых системах его нет
try:
    __import__('pysqlite3')
    sys.modules['sqlite3'] = sys.modules.pop('pysqlite3')
except ImportError:
    pass
