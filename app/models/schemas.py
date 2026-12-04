from pydantic import BaseModel


class ChatRequest(BaseModel):
    """Запрос к RAG-движку (только retrieval)."""
    domain: str
    question: str
    k: int = 4


class Chunk(BaseModel):
    """Чанк из базы знаний."""
    text: str
    source: str
    score: float


class ChatResponse(BaseModel):
    """Ответ RAG-движка — только chunks, без LLM."""
    domain: str
    chunks: list[Chunk]


class DomainsResponse(BaseModel):
    domains: list[str]
