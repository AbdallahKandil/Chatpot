from typing import Protocol


class LLMError(Exception):
    """Raised when we cannot get a reply from the model."""


class LLMClient(Protocol):
    async def generate(self, prompt: str) -> str: ...