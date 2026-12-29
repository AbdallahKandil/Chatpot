import asyncio
import logging
import random
from collections.abc import AsyncIterator

from app.llm.base import LLMClient, LLMError, Message

logger = logging.getLogger(__name__)


class RetryingClient:
    """Wraps any LLMClient and retries temporary failures."""

    def __init__(
        self, inner: LLMClient, max_attempts: int = 3, base_delay: float = 1.0
    ) -> None:
        self._inner = inner
        self._max_attempts = max_attempts
        self._base_delay = base_delay

    async def _wait_or_raise(self, error: LLMError, attempt: int) -> None:
        if not error.retryable or attempt >= self._max_attempts:
            logger.error("llm_failed attempt=%s reason=%s", attempt, error)
            raise error
        delay = self._base_delay * 2 ** (attempt - 1) + random.uniform(0, 0.5)
        logger.warning(
            "llm_retry attempt=%s delay=%.1fs reason=%s", attempt, delay, error
        )
        await asyncio.sleep(delay)

    async def generate(self, messages: list[Message]) -> str:
        attempt = 1
        while True:
            try:
                return await self._inner.generate(messages)
            except LLMError as error:
                await self._wait_or_raise(error, attempt)
                attempt += 1

    async def stream(self, messages: list[Message]) -> AsyncIterator[str]:
        attempt = 1
        while True:
            started = False
            try:
                async for chunk in self._inner.stream(messages):
                    started = True
                    yield chunk
                return
            except LLMError as error:
                if started:  # retrying now would repeat text already shown
                    raise
                await self._wait_or_raise(error, attempt)
                attempt += 1
