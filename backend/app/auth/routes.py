import asyncio
import uuid
from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.auth.rate_limit import RateLimiter
from app.auth.security import DUMMY_HASH, create_token, password_hash, read_token
from app.core.config import Settings, get_settings
from app.db.models import User

router = APIRouter(prefix="/auth", tags=["auth"])
login_limiter = RateLimiter(limit=10)
AppSettings = Annotated[Settings, Depends(get_settings)]


class Credentials(BaseModel):
    email: str = Field(max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=8, max_length=128)


def current_user(settings: AppSettings, session: str | None = Cookie(None)) -> uuid.UUID:
    """Every protected route depends on this."""
    user_id = read_token(session or "", settings.jwt_secret.get_secret_value())
    if user_id is None:
        raise HTTPException(401, "Please log in.")
    return user_id


UserId = Annotated[uuid.UUID, Depends(current_user)]


def start_session(response: Response, user_id: uuid.UUID, settings: Settings) -> None:
    response.set_cookie(
        "session",
        create_token(user_id, settings.jwt_secret.get_secret_value()),
        httponly=True,  # JavaScript cannot read it
        samesite="strict",  # other websites cannot send it
        secure=settings.cookie_secure,  # HTTPS only, when true
        max_age=8 * 3600,
    )


def limit_by_address(request: Request) -> None:
    login_limiter.check(request.client.host if request.client else "unknown")


@router.post("/register", status_code=201, dependencies=[Depends(limit_by_address)])
async def register(data: Credentials, request: Request, response: Response, settings: AppSettings) -> None:
    hashed = await asyncio.to_thread(password_hash.hash, data.password)
    user = User(email=data.email.lower(), password_hash=hashed)
    try:
        async with request.app.state.sessions.begin() as db:
            db.add(user)
    except IntegrityError as error:
        raise HTTPException(409, "This email is already registered.") from error
    start_session(response, user.id, settings)


@router.post("/login", status_code=204, dependencies=[Depends(limit_by_address)])
async def login(data: Credentials, request: Request, response: Response, settings: AppSettings) -> None:
    async with request.app.state.sessions() as db:
        user = await db.scalar(select(User).where(User.email == data.email.lower()))
    stored = user.password_hash if user else DUMMY_HASH
    valid = await asyncio.to_thread(password_hash.verify, data.password, stored)
    if user is None or not valid:
        raise HTTPException(401, "Wrong email or password.")
    start_session(response, user.id, settings)
    response.status_code = 204


@router.post("/logout", status_code=204)
async def logout(response: Response) -> None:
    response.delete_cookie("session")


@router.get("/me")
async def me(user_id: UserId) -> dict[str, uuid.UUID]:
    return {"id": user_id}
