from collections.abc import AsyncIterator

from app.llm.base import LLMError, Message


class FakeClient:
    def __init__(self, failures: int = 0) -> None:
        self._failures = failures  # how many calls fail before one succeeds

    async def generate(self, messages: list[Message]) -> str:
        if self._failures > 0:
            self._failures -= 1
            raise LLMError("Fake 503.", retryable=True)
        return "fake reply"

    async def stream(self, messages: list[Message]) -> AsyncIterator[str]:
        for word in (await self.generate(messages)).split():
            yield word + " "


class FakeEmbedder:
    async def embed_documents(self, texts: list[str], title: str) -> list[list[float]]:
        return [[1.0] * 768 for _ in texts]

    async def embed_query(self, question: str) -> list[float]:
        return [1.0] * 768
