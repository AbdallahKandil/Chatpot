import asyncio
import logging
from collections.abc import AsyncIterator

from google import genai
from google.genai import types

from app.llm.base import LLMError, Message

logger = logging.getLogger(__name__)


def to_llm_error(error: Exception) -> LLMError:
    """Translate any provider failure into our own error."""
    status = getattr(error, "status_code", None)
    logger.warning(
        "provider_error type=%s status=%s", type(error).__name__, status
    )
    if status in (401, 403):
        return LLMError("The API key was rejected.")
    if status == 404:
        return LLMError("The model name was not found.")
    if status == 429:
        return LLMError("Rate limit reached.", retryable=True)
    if status is not None and status >= 500:
        return LLMError("The model service is unavailable.", retryable=True)
    if status is not None:
        return LLMError(f"The request was rejected (HTTP {status}).")
    if isinstance(error, TimeoutError):
        return LLMError("The model took too long to answer.", retryable=True)
    if "Connection" in type(error).__name__ or "Connect" in type(error).__name__:
        return LLMError("Could not connect to the model.", retryable=True)
    return LLMError(f"Unexpected error: {type(error).__name__}")


def to_steps(messages: list[Message]) -> list[dict]:
    """Convert our messages into the shape Gemini expects."""
    types_by_role = {"user": "user_input", "assistant": "model_output"}
    return [
        {
            "type": types_by_role[message.role],
            "content": [{"type": "text", "text": message.content}],
        }
        for message in messages
    ]


class GeminiClient:
    def __init__(self, api_key: str, model: str, timeout_seconds: float) -> None:
        # attempts=1 turns off the SDK's own retries, so only ours run.
        options = types.HttpOptions(
            retry_options=types.HttpRetryOptions(attempts=1)
        )
        self._client = genai.Client(api_key=api_key, http_options=options)
        self._model = model
        self._timeout = timeout_seconds

    async def generate(self, messages: list[Message]) -> str:
        try:
            async with asyncio.timeout(self._timeout):
                interaction = await self._client.aio.interactions.create(
                    model=self._model, input=to_steps(messages), store=False
                )
        except Exception as error:
            raise to_llm_error(error) from error

        if not interaction.output_text:
            raise LLMError("The model returned no text.")
        return interaction.output_text

    async def stream(self, messages: list[Message]) -> AsyncIterator[str]:
        received_text = False
        try:
            async with asyncio.timeout(self._timeout):
                events = await self._client.aio.interactions.create(
                    model=self._model, input=to_steps(messages), store=False, stream=True
                )
            iterator = aiter(events)
            while True:
                # The timeout applies to each wait, not to the whole answer.
                async with asyncio.timeout(self._timeout):
                    event = await anext(iterator, None)
                if event is None:
                    break
                if event.event_type == "error":
                    raise LLMError("The model stopped with an error.", retryable=True)
                if event.event_type == "step.delta" and event.delta.type == "text":
                    received_text = True
                    yield event.delta.text
        except LLMError:
            raise
        except Exception as error:
            raise to_llm_error(error) from error

        if not received_text:
            raise LLMError("The model returned no text.")
