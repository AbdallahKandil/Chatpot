from typing import Annotated

from fastapi import Depends, FastAPI

from app.core.config import Settings, get_settings

async def lifespan(app: FastAPI):
    get_settings()  # raises here if configuration is wrong
    yield


app = FastAPI(title="Document Assistant", lifespan=lifespan)


@app.get("/health")
def health(settings: Annotated[Settings, Depends(get_settings)]) -> dict[str, str | bool]:
    key = settings.gemini_api_key.get_secret_value()
    return {"status": "ok", "llm_key_configured": bool(key)}