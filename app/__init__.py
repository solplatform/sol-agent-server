"""
SolAgent Backend — thin server for RAG retrieval.

Monkey-patch for pysqlite3 (ChromaDB requires sqlite3).
"""
import importlib
import sys

# ChromaDB requires pysqlite3, but it may not be installed on some systems
try:
    __import__('pysqlite3')
    sys.modules['sqlite3'] = sys.modules.pop('pysqlite3')
except ImportError:
    pass
