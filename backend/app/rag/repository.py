import uuid
from dataclasses import dataclass

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import ChunkRow, Document


@dataclass(frozen=True)
class Excerpt:
    filename: str
    page: int
    content: str


class DocumentRepository:
    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self._sessions = sessions

    async def add(
        self, user_id: uuid.UUID, filename: str, chunks: list[tuple[int, str]], vectors: list[list[float]]
    ) -> uuid.UUID:
        async with self._sessions.begin() as session:  # all or nothing
            document = Document(user_id=user_id, filename=filename)
            session.add(document)
            await session.flush()
            session.add_all(
                ChunkRow(document_id=document.id, page=page, content=text, embedding=vector)
                for (page, text), vector in zip(chunks, vectors, strict=True)
            )
            return document.id

    async def all(self, user_id: uuid.UUID) -> list[Document]:
        async with self._sessions() as session:
            query = select(Document).where(Document.user_id == user_id).order_by(Document.created_at)
            return list((await session.scalars(query)).all())

    async def delete(self, document_id: uuid.UUID, user_id: uuid.UUID) -> bool:
        query = delete(Document).where(Document.id == document_id, Document.user_id == user_id)
        async with self._sessions.begin() as session:
            return (await session.execute(query)).rowcount > 0

    async def search(self, user_id: uuid.UUID, vector: list[float], limit: int) -> list[Excerpt]:
        query = (
            select(Document.filename, ChunkRow.page, ChunkRow.content)
            .join(ChunkRow, ChunkRow.document_id == Document.id)
            .where(Document.user_id == user_id)  # only your own documents
            .order_by(ChunkRow.embedding.cosine_distance(vector))  # closest meaning first
            .limit(limit)
        )
        async with self._sessions() as session:
            return [Excerpt(*row) for row in (await session.execute(query)).all()]

    async def has_documents(self, user_id: uuid.UUID) -> bool:
        async with self._sessions() as session:
            return await session.scalar(select(Document.id).where(Document.user_id == user_id).limit(1)) is not None
