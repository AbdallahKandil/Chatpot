
import json
import logging
from typing import Annotated, AsyncIterator

from fastapi import Depends, FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.core.config import Settings, get_settings
from app.llm.base import LLMClient, LLMError
from app.llm.gemini import GeminiClient


logger = logging.getLogger(__name__)


async def lifespan(app: FastAPI):
    get_settings()
    yield


app = FastAPI(
    title="Document Assistant",
    lifespan=lifespan,
)


class ChatRequest(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=20000,
    )


def get_llm_client(
    settings: Annotated[Settings, Depends(get_settings)],
) -> LLMClient:
    return GeminiClient(
        api_key=settings.gemini_api_key.get_secret_value(),
        model=settings.gemini_model,
    )


def sse_event(event: str, data: dict) -> str:
    return (
        f"event: {event}\n"
        f"data: {json.dumps(data, ensure_ascii=False)}\n\n"
    )


@app.get("/health")
def health(
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, str | bool]:
    key = settings.gemini_api_key.get_secret_value()

    return {
        "status": "ok",
        "llm_key_configured": bool(key),
    }


@app.post("/api/chat/stream")
async def chat_stream(
    request: ChatRequest,
    client: Annotated[LLMClient, Depends(get_llm_client)],
) -> StreamingResponse:

    async def event_generator() -> AsyncIterator[str]:
        try:
            async for chunk in client.generate_stream(
                request.question
            ):
                yield sse_event(
                    "token",
                    {"text": chunk},
                )

            yield sse_event("done", {"status": "completed"})

        except LLMError:
            logger.exception("LLM streaming error")

            yield sse_event(
                "error",
                {"message": "Unable to generate a response."},
            )

        except Exception:
            logger.exception("Unexpected streaming error")

            yield sse_event(
                "error",
                {"message": "An unexpected error occurred."},
            )

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
