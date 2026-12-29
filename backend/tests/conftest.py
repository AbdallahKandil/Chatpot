import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import make_url, text
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import Settings

# Tests use their own database, because they delete all its tables.
real_url = make_url(Settings().database_url.get_secret_value())
os.environ["DATABASE_URL"] = real_url.set(database="chatbot_test").render_as_string(hide_password=False)
os.environ["JWT_SECRET"] = "test-secret-that-is-long-enough-123456"
os.environ["GEMINI_API_KEY"] = "fake"  # tests never call Google
os.environ["COOKIE_SECURE"] = "false"

from app.db.models import Base  # noqa: E402
from app.llm.fake import FakeClient, FakeEmbedder  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture
def make_client():
    with TestClient(app) as first:

        async def reset() -> None:
            engine = create_async_engine(os.environ["DATABASE_URL"])
            async with engine.begin() as connection:
                await connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
                await connection.run_sync(Base.metadata.drop_all)
                await connection.run_sync(Base.metadata.create_all)
            await engine.dispose()

        first.portal.call(reset)
        # Swap the real model for fakes.
        app.state.chat_service._llm = FakeClient()
        app.state.document_service._embedder = FakeEmbedder()

        def build(email: str) -> TestClient:
            client = TestClient(app)  # its own cookies, so its own user
            client.portal = first.portal
            response = client.post("/auth/register", json={"email": email, "password": "password123"})
            assert response.status_code == 201
            return client

        yield build
