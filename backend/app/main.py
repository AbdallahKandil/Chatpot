from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.chat.repository import ChatRepository
from app.chat.routes import router as chat_router
from app.chat.service import ChatService
from app.core.config import Settings, get_settings
from app.core.log_setup import setup_logging
from app.llm.gemini import GeminiClient
from app.llm.retry import RetryingClient


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()  # raises here if configuration is wrong
    setup_logging(settings.log_level)

    engine = create_async_engine(
        settings.database_url.get_secret_value(), pool_pre_ping=True
    )
    gemini = GeminiClient(
        api_key=settings.gemini_api_key.get_secret_value(),
        model=settings.gemini_model,
        timeout_seconds=settings.llm_timeout_seconds,
    )
    app.state.chat_service = ChatService(
        repository=ChatRepository(async_sessionmaker(engine, expire_on_commit=False)),
        llm=RetryingClient(gemini, max_attempts=settings.llm_max_attempts),
        history_limit=settings.history_max_messages,
    )
    yield
    await engine.dispose()


app = FastAPI(title="Document Assistant", lifespan=lifespan)
app.include_router(chat_router)


@app.get("/health")
def health(settings: Annotated[Settings, Depends(get_settings)]) -> dict[str, str | bool]:
    key = settings.gemini_api_key.get_secret_value()
    return {"status": "ok", "llm_key_configured": bool(key)}
