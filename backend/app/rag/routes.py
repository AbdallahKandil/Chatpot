import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile

from app.auth.rate_limit import RateLimiter
from app.auth.routes import UserId
from app.llm.base import LLMError
from app.rag.pdf import DocumentError
from app.rag.service import DocumentService

MAX_BYTES = 10 * 1024 * 1024
upload_limiter = RateLimiter(limit=5)
router = APIRouter(prefix="/documents", tags=["documents"])


def get_service(request: Request) -> DocumentService:
    return request.app.state.document_service


Service = Annotated[DocumentService, Depends(get_service)]


@router.get("")
async def list_documents(user_id: UserId, service: Service) -> list[dict]:
    return [{"id": d.id, "filename": d.filename} for d in await service.repository.all(user_id)]


@router.post("", status_code=201)
async def upload(file: UploadFile, user_id: UserId, service: Service) -> dict[str, uuid.UUID]:
    upload_limiter.check(str(user_id))
    data = await file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "The file is larger than 10 MB.")
    if not data.startswith(b"%PDF"):  # check the content, not just the name
        raise HTTPException(415, "Only PDF files are supported.")
    try:
        return {"id": await service.add_pdf(user_id, file.filename or "document.pdf", data)}
    except DocumentError as error:
        raise HTTPException(422, str(error)) from error
    except LLMError as error:
        raise HTTPException(503, str(error)) from error


@router.delete("/{document_id}", status_code=204)
async def remove(document_id: uuid.UUID, user_id: UserId, service: Service) -> None:
    if not await service.repository.delete(document_id, user_id):
        raise HTTPException(404, "Document not found")
