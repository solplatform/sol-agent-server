from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Запрос к RAG-движку (только retrieval)."""
    domain: str = Field(min_length=1, max_length=64)
    question: str = Field(min_length=1, max_length=4000)
    k: int = Field(default=4, ge=1, le=50)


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
