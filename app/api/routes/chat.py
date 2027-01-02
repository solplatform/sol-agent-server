from fastapi import APIRouter, HTTPException, status

from app.core.logging import setup_logger
from app.domains.manager import domain_exists
from app.models.schemas import ChatRequest, ChatResponse
from app.rag.engine import RAGEngine

router = APIRouter(tags=["Chat"])
logger = setup_logger("solagent.chat")

# One RAGEngine per process: embeddings are shared (singleton in engine),
# caching engine by domain is no longer needed.
_rag_engine: RAGEngine | None = None


def _get_rag_engine() -> RAGEngine:
    global _rag_engine
    if _rag_engine is None:
        _rag_engine = RAGEngine()
    return _rag_engine


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    """RAG retrieval endpoint (synchronous — FastAPI executes in threadpool,
    so heavy encode/search do not block the event loop)."""
    logger.info(f"Chat request: domain={request.domain}, question={request.question[:50]}...")

    if not domain_exists(request.domain):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Domain '{request.domain}' not found",
        )

    try:
        chunks = _get_rag_engine().search(
            request.domain,
            request.question,
            k=request.k,
        )
        return ChatResponse(domain=request.domain, chunks=chunks)
    except FileNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception:
        logger.exception("RAG error")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal RAG error (see server logs)",
        )
