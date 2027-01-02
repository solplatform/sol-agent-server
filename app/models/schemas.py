from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Request to RAG engine (retrieval only)."""
    domain: str = Field(min_length=1, max_length=64)
    question: str = Field(min_length=1, max_length=4000)
    k: int = Field(default=4, ge=1, le=50)


class Chunk(BaseModel):
    """Chunk from knowledge base."""
    text: str
    source: str
    score: float


class ChatResponse(BaseModel):
    """RAG engine response — chunks only, no LLM."""
    domain: str
    chunks: list[Chunk]


class DomainsResponse(BaseModel):
    domains: list[str]
