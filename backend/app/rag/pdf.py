from io import BytesIO

from pypdf import PdfReader


class DocumentError(Exception):
    """The uploaded file cannot be used."""


def read_pages(data: bytes) -> list[str]:
    try:
        reader = PdfReader(BytesIO(data))
        # PostgreSQL rejects the NUL character, so remove it.
        pages = [(page.extract_text() or "").replace("\x00", "") for page in reader.pages]
    except Exception as error:
        raise DocumentError("This PDF could not be read.") from error
    if not any(page.strip() for page in pages):
        raise DocumentError("No text found. Scanned PDFs need OCR first.")
    return pages
