import asyncio

from google import genai

from app.llm.base import LLMError


class GeminiClient:
    def __init__(self, api_key: str, model: str, timeout_seconds: float = 30) -> None:
        self._client = genai.Client(api_key=api_key)
        self._model = model
        self._timeout = timeout_seconds

    async def generate(self, prompt: str) -> str:
        try:
            async with asyncio.timeout(self._timeout):
                interaction = await self._client.aio.interactions.create(
                    model=self._model, input=prompt, store=False
                )
        except TimeoutError as error:
            raise LLMError("The model took too long to answer.") from error
        except Exception as error:
            raise LLMError(f"The model call failed: {type(error).__name__}") from error

        if not interaction.output_text:
            raise LLMError("The model returned no text.")
        return interaction.output_text