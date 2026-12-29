import asyncio
from typing import Protocol

from google import genai
from google.genai import types

from app.llm.gemini import to_llm_error

DIMENSIONS = 768  # must match the database column
BATCH_SIZE = 20


class Embedder(Protocol):
    async def embed_documents(self, texts: list[str], title: str) -> list[list[float]]: ...

    async def embed_query(self, question: str) -> list[float]: ...


class GeminiEmbedder:
    def __init__(self, api_key: str, model: str, timeout_seconds: float) -> None:
        # Here we let the SDK do the retrying.
        options = types.HttpOptions(retry_options=types.HttpRetryOptions(attempts=4))
        self._client = genai.Client(api_key=api_key, http_options=options)
        self._model = model
        self._timeout = timeout_seconds

    async def _embed(self, texts: list[str]) -> list[list[float]]:
        # One Content per text gives one vector per text.
        contents = [types.Content(parts=[types.Part.from_text(text=t)]) for t in texts]
        try:
            async with asyncio.timeout(self._timeout):
                result = await self._client.aio.models.embed_content(
                    model=self._model,
                    contents=contents,
                    config=types.EmbedContentConfig(output_dimensionality=DIMENSIONS),
                )
        except Exception as error:
            raise to_llm_error(error) from error
        return [embedding.values for embedding in result.embeddings]

    async def embed_documents(self, texts: list[str], title: str) -> list[list[float]]:
        prepared = [f"title: {title} | text: {text}" for text in texts]
        vectors: list[list[float]] = []
        for start in range(0, len(prepared), BATCH_SIZE):
            vectors += await self._embed(prepared[start : start + BATCH_SIZE])
        return vectors

    async def embed_query(self, question: str) -> list[float]:
        return (await self._embed([f"task: search result | query: {question}"]))[0]
