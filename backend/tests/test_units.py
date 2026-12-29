import asyncio
import uuid

import pytest

from app.auth.security import create_token, read_token
from app.llm.base import Message
from app.llm.fake import FakeClient
from app.llm.retry import RetryingClient
from app.rag.chunking import split_text

SECRET = "a-test-secret-that-is-long-enough-123"


def test_chunks_respect_size() -> None:
    chunks = split_text("word " * 1000, size=200, overlap=30)
    assert len(chunks) > 1
    assert all(len(chunk) <= 200 for chunk in chunks)


def test_retry_recovers() -> None:
    client = RetryingClient(FakeClient(failures=2), max_attempts=3, base_delay=0)
    assert asyncio.run(client.generate([Message("user", "Hi")])) == "fake reply"


@pytest.mark.parametrize("hours", [-1])
def test_expired_token_is_rejected(hours: int) -> None:
    assert read_token(create_token(uuid.uuid4(), SECRET, hours), SECRET) is None
