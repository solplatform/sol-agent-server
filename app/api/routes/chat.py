from fastapi import APIRouter, HTTPException, status
from app.models.schemas import ChatRequest, ChatResponse
from app.domains.manager import domain_exists
from app.rag.engine import RAGEngine
from app.core.logging import setup_logger

router = APIRouter()
logger = setup_logger("solagent.chat")

# In-memory cache of RAG engines by domain
_rag_cache: dict[str, RAGEngine] = {}


def _get_rag_engine(domain_name: str) -> RAGEngine:
    """Return RAG engine for domain (cached)."""
    if domain_name not in _rag_cache:
        _rag_cache[domain_name] = RAGEngine()
    return _rag_cache[domain_name]


def invalidate_rag_cache(domain_name: str) -> None:
    """Invalidate RAG engine cache for a domain.

    Called by CLI reindex scripts so the next chat request
    creates a fresh RAGEngine with the updated ChromaDB.
    """
    if domain_name in _rag_cache:
        _rag_cache[domain_name].invalidate(domain_name)
        del _rag_cache[domain_name]


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    RAG retrieval endpoint.
    
    Возвращает chunks из базы знаний. LLM генерирует ответ на фронте.
    """
    logger.info(f"Chat request: domain={request.domain}, question={request.question[:50]}...")
    
    # Check if domain exists
    if not domain_exists(request.domain):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Domain '{request.domain}' not found"
        )
    
    try:
        # Get RAG engine for domain
        rag = _get_rag_engine(request.domain)
        
        # Search for relevant chunks
        chunks = rag.search(
            request.domain,
            request.question,
            k=request.k
        )
        
        return ChatResponse(
            domain=request.domain,
            chunks=chunks
        )
    except FileNotFoundError as e:
        # No .md files or knowledge base
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        # Error during search
        logger.error(f"RAG error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Search error: {str(e)}"
        )
