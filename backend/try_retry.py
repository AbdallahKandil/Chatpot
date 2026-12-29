import asyncio
import logging

from app.llm.base import Message
from app.llm.fake import FakeClient
from app.llm.retry import RetryingClient


async def main() -> None:
    client = RetryingClient(FakeClient(failures=2), max_attempts=3)
    print(await client.generate([Message("user", "Hi")]))


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
asyncio.run(main())
