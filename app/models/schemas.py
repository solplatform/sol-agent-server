from pydantic import BaseModel


class ChatRequest(BaseModel):
    message: str
    domain: str = "flexisip"
    
    # Параметры LLM (передаёт пользователь)
    api_key: str
    model: str = "gpt-4o-mini"
    base_url: str | None = None   # если None — будет https://api.openai.com/v1


class ChatResponse(BaseModel):
    answer: str
    domain: str


class DomainsResponse(BaseModel):
    domains: list[str]
