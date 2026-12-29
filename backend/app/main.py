from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.auth.routes import router as auth_router
from app.chat.repository import ChatRepository
from app.chat.routes import router as chat_router
from app.chat.service import ChatService
from app.core.config import Settings, get_settings
from app.core.log_setup import setup_logging
from app.llm.embeddings import GeminiEmbedder
from app.llm.gemini import GeminiClient
from app.llm.retry import RetryingClient
from app.rag.repository import DocumentRepository
from app.rag.routes import router as documents_router
from app.rag.service import DocumentService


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
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    app.state.sessions = sessions
    embedder = GeminiEmbedder(
        api_key=settings.gemini_api_key.get_secret_value(),
        model=settings.gemini_embedding_model,
        timeout_seconds=settings.llm_timeout_seconds,
    )
    documents = DocumentService(DocumentRepository(sessions), embedder)
    app.state.document_service = documents
    app.state.chat_service = ChatService(
        repository=ChatRepository(sessions),
        llm=RetryingClient(gemini, max_attempts=settings.llm_max_attempts),
        documents=documents,
        history_limit=settings.history_max_messages,
    )
    yield
    await engine.dispose()


app = FastAPI(title="Document Assistant", lifespan=lifespan)
app.include_router(auth_router)
app.include_router(chat_router)
app.include_router(documents_router)


@app.get("/health")
def health(settings: Annotated[Settings, Depends(get_settings)]) -> dict[str, str | bool]:
    key = settings.gemini_api_key.get_secret_value()
    return {"status": "ok", "llm_key_configured": bool(key)}
