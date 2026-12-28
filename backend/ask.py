import asyncio
import sys

from app.core.config import get_settings
from app.llm.base import LLMClient, LLMError
from app.llm.gemini import GeminiClient
from app.llm.fake import FakeClient

async def ask(client: LLMClient, question: str) -> None:
    try:
        print(await client.generate(question))
    except LLMError as error:
        print(f"Error: {error}")


# def main() -> None:
#     settings = get_settings()
#     client = GeminiClient(
#         api_key=settings.gemini_api_key.get_secret_value(),
#         model=settings.gemini_model,
#     )
#     asyncio.run(ask(client, " ".join(sys.argv[1:]) or "Say hello in one sentence."))

def main() -> None:
    client = FakeClient()
    asyncio.run(ask(client, " ".join(sys.argv[1:]) or "Say hello"))

if __name__ == "__main__":
    main()