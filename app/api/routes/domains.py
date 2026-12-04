from fastapi import APIRouter
from app.domains.manager import get_available_domains
from app.models.schemas import DomainsResponse

router = APIRouter(tags=["Domains"])


@router.get("/domains", response_model=DomainsResponse)
async def list_domains():
    """Возвращает список всех доступных доменов."""
    domains = get_available_domains()
    return DomainsResponse(domains=domains)
