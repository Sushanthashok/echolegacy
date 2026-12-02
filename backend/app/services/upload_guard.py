"""
Upload validation helpers — bounded chunked reads & magic-byte media verification.
Prevents unbounded RAM buffering and blocks SVG/HTML Stored XSS payloads.
"""
from fastapi import HTTPException, UploadFile, status

SAFE_IMAGE_MIMES = {
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "image/gif": ".gif",
}

SAFE_VIDEO_MIMES = {
    "video/mp4": ".mp4",
    "video/webm": ".webm",
    "video/quicktime": ".mov",
}

ALLOWED_AUDIO_MIMES = {
    "audio/webm",
    "audio/wav",
    "audio/x-wav",
    "audio/mp4",
    "audio/mpeg",
    "audio/mp3",
    "audio/ogg",
    "video/webm",
    "application/octet-stream",
}


async def read_upload_limited(upload_file: UploadFile, max_bytes: int, empty_msg: str = "Uploaded file is empty") -> bytes:
    """Read an UploadFile in 64 KB chunks and abort immediately if it exceeds max_bytes."""
    chunks: list[bytes] = []
    total = 0
    chunk_size = 65536
    while True:
        chunk = await upload_file.read(chunk_size)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File exceeds maximum allowed size of {max_bytes // (1024 * 1024)}MB",
            )
        chunks.append(chunk)

    if total == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=empty_msg)
    return b"".join(chunks)


def _looks_like_text_markup(data: bytes) -> bool:
    head = data[:256].lstrip().lower()
    return (
        head.startswith(b"<svg")
        or head.startswith(b"<?xml")
        or head.startswith(b"<!doctype html")
        or head.startswith(b"<html")
        or b"<script" in head
    )


def _matches_image_magic(data: bytes, mime: str) -> bool:
    if mime in ("image/jpeg", "image/jpg"):
        return data.startswith(b"\xff\xd8\xff")
    if mime == "image/png":
        return data.startswith(b"\x89PNG\r\n\x1a\n")
    if mime == "image/gif":
        return data.startswith((b"GIF87a", b"GIF89a"))
    if mime == "image/webp":
        return len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    return False


def _matches_video_magic(data: bytes, mime: str) -> bool:
    if mime == "video/webm":
        return data.startswith(b"\x1a\x45\xdf\xa3")
    if mime in ("video/mp4", "video/quicktime"):
        return len(data) >= 12 and b"ftyp" in data[4:16]
    return False


def validate_media_payload(data: bytes, content_type: str) -> tuple[str, str, str]:
    """
    Validate photo/video upload MIME and magic bytes.
    Explicitly rejects SVG and HTML/XML payloads to prevent Stored XSS.
    Returns (media_type_str, canonical_mime, canonical_ext).
    """
    mime = (content_type or "").split(";")[0].strip().lower()

    if "svg" in mime or _looks_like_text_markup(data):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="SVG and markup files are not permitted for security reasons",
        )

    if mime in SAFE_IMAGE_MIMES:
        if not _matches_image_magic(data, mime):
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail="File content does not match declared image format",
            )
        canonical_mime = "image/jpeg" if mime == "image/jpg" else mime
        return "photo", canonical_mime, SAFE_IMAGE_MIMES[mime]

    if mime in SAFE_VIDEO_MIMES:
        if not _matches_video_magic(data, mime):
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail="File content does not match declared video format",
            )
        return "video", mime, SAFE_VIDEO_MIMES[mime]

    raise HTTPException(
        status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
        detail="Only JPEG, PNG, WEBP, GIF images and MP4, WebM, MOV videos are supported",
    )


def validate_audio_payload(data: bytes, content_type: str) -> None:
    """Validate audio recording format and reject HTML/SVG polyglots."""
    mime = (content_type or "").split(";")[0].strip().lower()
    if mime and mime not in ALLOWED_AUDIO_MIMES and not mime.startswith("audio/"):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported audio format '{content_type}'. Please upload WebM, WAV, or MP3.",
        )
    if _looks_like_text_markup(data):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Invalid audio payload",
        )
