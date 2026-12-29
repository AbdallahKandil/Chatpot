from collections.abc import AsyncIterator
from typing import Protocol


class LLMError(Exception):
    """Raised when we cannot get a reply from the model."""

    def __init__(self, message: str, retryable: bool = False) -> None:
        super().__init__(message)
        self.retryable = retryable


class LLMClient(Protocol):
    async def generate(self, prompt: str) -> str: ...

    def stream(self, prompt: str) -> AsyncIterator[str]: ...
