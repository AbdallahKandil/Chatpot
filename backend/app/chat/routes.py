import json
import logging
import uuid
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.auth.rate_limit import RateLimiter
from app.auth.routes import UserId
from app.chat.service import ChatService
from app.llm.base import LLMError

logger = logging.getLogger(__name__)
message_limiter = RateLimiter(limit=10)
router = APIRouter(prefix="/conversations", tags=["chat"])


class Question(BaseModel):
    content: str = Field(min_length=1, max_length=4000)


def get_service(request: Request) -> ChatService:
    return request.app.state.chat_service


Service = Annotated[ChatService, Depends(get_service)]


async def require_conversation(
    conversation_id: uuid.UUID, user_id: uuid.UUID, service: ChatService
) -> None:
    # Same 404 for "missing" and "not yours", so IDs reveal nothing.
    if not await service.repository.owns(conversation_id, user_id):
        raise HTTPException(status_code=404, detail="Conversation not found")


@router.post("", status_code=201)
async def create_conversation(user_id: UserId, service: Service) -> dict[str, uuid.UUID]:
    return {"id": await service.repository.create_conversation(user_id)}


@router.get("/{conversation_id}/messages")
async def list_messages(
    conversation_id: uuid.UUID, user_id: UserId, service: Service
) -> list[dict]:
    await require_conversation(conversation_id, user_id, service)
    messages = await service.repository.history(conversation_id)
    return [{"role": m.role, "content": m.content} for m in messages]


@router.post("/{conversation_id}/messages")
async def send_message(
    conversation_id: uuid.UUID, question: Question, user_id: UserId, service: Service
) -> StreamingResponse:
    message_limiter.check(str(user_id))
    await require_conversation(conversation_id, user_id, service)

    async def events() -> AsyncIterator[str]:
        # One JSON object per line, so the frontend can tell text from errors.
        try:
            async for chunk in service.reply(user_id, conversation_id, question.content):
                yield json.dumps({"type": "delta", "text": chunk}) + "\n"
            yield json.dumps({"type": "done"}) + "\n"
        except LLMError as error:
            yield json.dumps({"type": "error", "message": str(error)}) + "\n"
        except Exception:
            logger.exception("chat_failed conversation=%s", conversation_id)
            yield json.dumps({"type": "error", "message": "Server error."}) + "\n"

    return StreamingResponse(events(), media_type="application/x-ndjson")
