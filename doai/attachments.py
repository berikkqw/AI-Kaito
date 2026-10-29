import base64
from pathlib import Path


def load_attachment(path: str) -> tuple[dict, int]:
    source = Path(path)
    size = source.stat().st_size
    if size > 10 * 1024 * 1024:
        raise ValueError("attachment_large")
    suffix = source.suffix.lower()
    if suffix in {".txt", ".md", ".csv", ".json", ".log"}:
        data = {"type": "text", "text": f"Attachment: {source.name}\n" + source.read_text(encoding="utf-8", errors="replace")}
    elif suffix == ".pdf":
        data = {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": base64.b64encode(source.read_bytes()).decode("ascii")}}
    elif suffix in {".png", ".jpg", ".jpeg", ".webp"}:
        media = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}[suffix]
        data = {"type": "image", "source": {"type": "base64", "media_type": media, "data": base64.b64encode(source.read_bytes()).decode("ascii")}}
    else:
        raise ValueError("attachment_error")
    return data, size
