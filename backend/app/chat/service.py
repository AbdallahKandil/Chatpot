import uuid
from collections.abc import AsyncIterator

from app.chat.repository import ChatRepository
from app.llm.base import LLMClient, Message


class ChatService:
    def __init__(
        self, repository: ChatRepository, llm: LLMClient, history_limit: int
    ) -> None:
        self.repository = repository
        self._llm = llm
        self._history_limit = history_limit

    async def reply(
        self, conversation_id: uuid.UUID, question: str
    ) -> AsyncIterator[str]:
        history = await self.repository.history(conversation_id, self._history_limit)
        messages = [*history, Message("user", question)]

        chunks: list[str] = []
        async for chunk in self._llm.stream(messages):
            chunks.append(chunk)
            yield chunk

        # Reached only if the whole answer arrived.
        await self.repository.save_turn(conversation_id, question, "".join(chunks))
