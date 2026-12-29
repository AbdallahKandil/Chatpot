import uuid
from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash

password_hash = PasswordHash.recommended()  # Argon2
# Checked when the email is unknown, so both cases take about the same time.
DUMMY_HASH = password_hash.hash("not-a-real-password")


def create_token(user_id: uuid.UUID, secret: str, hours: int = 8) -> str:
    expires = datetime.now(UTC) + timedelta(hours=hours)
    return jwt.encode({"sub": str(user_id), "exp": expires}, secret, algorithm="HS256")


def read_token(token: str, secret: str) -> uuid.UUID | None:
    try:
        data = jwt.decode(token, secret, algorithms=["HS256"], options={"require": ["exp", "sub"]})
        return uuid.UUID(data["sub"])
    except (jwt.InvalidTokenError, ValueError):
        return None
