import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import Conversation, MessageRow
from app.llm.base import Message


class ChatRepository:
    """The only place that reads and writes chat tables."""

    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self._sessions = sessions

    async def create_conversation(self, user_id: uuid.UUID) -> uuid.UUID:
        async with self._sessions.begin() as session:
            conversation = Conversation(user_id=user_id)
            session.add(conversation)
            await session.flush()
            return conversation.id

    async def owns(self, conversation_id: uuid.UUID, user_id: uuid.UUID) -> bool:
        async with self._sessions() as session:
            row = await session.get(Conversation, conversation_id)
            return row is not None and row.user_id == user_id

    async def history(
        self, conversation_id: uuid.UUID, limit: int | None = None
    ) -> list[Message]:
        query = (
            select(MessageRow)
            .where(MessageRow.conversation_id == conversation_id)
            .order_by(MessageRow.id.desc())  # newest first, so limit keeps recent
            .limit(limit)
        )
        async with self._sessions() as session:
            rows = (await session.scalars(query)).all()
        return [Message(row.role, row.content) for row in reversed(rows)]

    async def save_turn(
        self, conversation_id: uuid.UUID, question: str, answer: str
    ) -> None:
        async with self._sessions.begin() as session:  # both rows or neither
            for role, content in (("user", question), ("assistant", answer)):
                session.add(
                    MessageRow(
                        conversation_id=conversation_id, role=role, content=content
                    )
                )
                await session.flush()  # keeps the ids in this order
