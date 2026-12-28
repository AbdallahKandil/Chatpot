import asyncio

from google import genai

from app.llm.base import LLMError





class FakeClient:
    async def generate(self, prompt: str) -> str:
        if prompt == "timeout":
            raise LLMError("The model took too long to answer.")
        return "fake reply"