def split_text(text: str, size: int = 1000, overlap: int = 150) -> list[str]:
    """Cut text into pieces of about `size` characters that overlap a little."""
    text = " ".join(text.split())  # tidy spaces and line breaks
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            space = text.rfind(" ", start + size // 2, end)
            if space != -1:  # avoid cutting a word in half
                end = space
        chunks.append(text[start:end].strip())
        if end == len(text):
            break
        start = end - overlap
    return chunks
