from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.core.logging import setup_logger
from app.api.routes import health, domains, chat

logger = setup_logger()
settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.DEBUG
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix="/api")
app.include_router(domains.router, prefix="/api")
app.include_router(chat.router, prefix="/api")


@app.on_event("startup")
async def on_startup():
    logger.info(f"Запуск {settings.APP_NAME}")


@app.on_event("shutdown")
async def on_shutdown():
    logger.info("Остановка приложения")
