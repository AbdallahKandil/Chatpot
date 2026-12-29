import asyncio
import sys

from app.core.config import get_settings
from app.core.log_setup import setup_logging
from app.llm.base import LLMClient, LLMError, Message
from app.llm.gemini import GeminiClient
from app.llm.retry import RetryingClient


async def ask(client: LLMClient, question: str) -> None:
    try:
        async for chunk in client.stream([Message("user", question)]):
            print(chunk, end="", flush=True)
        print()
    except LLMError as error:
        print(f"\nError: {error}")


def main() -> None:
    settings = get_settings()
    setup_logging(settings.log_level)
    gemini = GeminiClient(
        api_key=settings.gemini_api_key.get_secret_value(),
        model=settings.gemini_model,
        timeout_seconds=settings.llm_timeout_seconds,
    )
    client = RetryingClient(gemini, max_attempts=settings.llm_max_attempts)
    asyncio.run(ask(client, " ".join(sys.argv[1:]) or "Say hello in one sentence."))


if __name__ == "__main__":
    main()
