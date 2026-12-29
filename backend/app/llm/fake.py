from collections.abc import AsyncIterator

from app.llm.base import LLMError


class FakeClient:
    def __init__(self, failures: int = 0) -> None:
        self._failures = failures  # how many calls fail before one succeeds

    async def generate(self, prompt: str) -> str:
        if self._failures > 0:
            self._failures -= 1
            raise LLMError("Fake 503.", retryable=True)
        return "fake reply"

    async def stream(self, prompt: str) -> AsyncIterator[str]:
        for word in (await self.generate(prompt)).split():
            yield word + " "
