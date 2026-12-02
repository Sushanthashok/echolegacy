"""
Pluggable Object Storage Service.
Supports local filesystem ('local') and S3-compatible object storage ('s3' — Cloudflare R2, AWS S3, MinIO).
"""
import logging
import os
from typing import Optional

from app.config import get_settings

logger = logging.getLogger(__name__)


def is_s3_ref(ref: Optional[str]) -> bool:
    return bool(ref and ref.startswith("s3://"))


def _parse_s3_ref(ref: str) -> tuple[str, str]:
    without_scheme = ref[len("s3://"):]
    bucket, _, key = without_scheme.partition("/")
    return bucket, key


def get_s3_client():
    import boto3
    from botocore.config import Config

    settings = get_settings()
    config_kwargs = {"signature_version": "s3v4"}
    if settings.s3_endpoint_url:
        # Custom S3 endpoints (Supabase Storage S3, MinIO, R2) require/work cleanly with path-style addressing
        config_kwargs["s3"] = {"addressing_style": "path"}
    kwargs: dict = {
        "service_name": "s3",
        "region_name": settings.s3_region or "auto",
        "config": Config(**config_kwargs),
    }
    if settings.s3_endpoint_url:
        kwargs["endpoint_url"] = settings.s3_endpoint_url
    if settings.s3_access_key_id and settings.s3_secret_access_key:
        kwargs["aws_access_key_id"] = settings.s3_access_key_id
        kwargs["aws_secret_access_key"] = settings.s3_secret_access_key
    return boto3.client(**kwargs)


def save_bytes(
    key: str,
    data: bytes,
    content_type: str = "application/octet-stream",
    local_dir: Optional[str] = None,
) -> str:
    """
    Save bytes either to S3/R2 (returning 's3://<bucket>/<key>')
    or to local disk (returning the local filesystem path).
    """
    settings = get_settings()
    if settings.storage_backend == "s3":
        if not settings.s3_bucket:
            raise ValueError("S3_BUCKET must be configured when STORAGE_BACKEND=s3")
        client = get_s3_client()
        client.put_object(
            Bucket=settings.s3_bucket,
            Key=key.lstrip("/"),
            Body=data,
            ContentType=content_type,
        )
        return f"s3://{settings.s3_bucket}/{key.lstrip('/')}"

    base_dir = local_dir or settings.audio_storage_path
    os.makedirs(base_dir, exist_ok=True)
    filename = os.path.basename(key)
    file_path = os.path.join(base_dir, filename)
    with open(file_path, "wb") as f:
        f.write(data)
    return file_path


def exists(ref: Optional[str]) -> bool:
    """Return True if the stored object/file exists."""
    if not ref:
        return False
    if is_s3_ref(ref):
        bucket, key = _parse_s3_ref(ref)
        try:
            get_s3_client().head_object(Bucket=bucket, Key=key)
            return True
        except Exception:
            return False
    return os.path.exists(ref)


def load_bytes(ref: str) -> Optional[bytes]:
    """Read raw bytes from S3/R2 or local disk."""
    if not ref:
        return None
    if is_s3_ref(ref):
        bucket, key = _parse_s3_ref(ref)
        resp = get_s3_client().get_object(Bucket=bucket, Key=key)
        return resp["Body"].read()
    if not os.path.exists(ref):
        return None
    with open(ref, "rb") as f:
        return f.read()


def iter_chunks(ref: str, chunk_size: int = 65536):
    """Yield binary chunks from S3/R2 StreamingBody or local disk without full RAM buffering."""
    if is_s3_ref(ref):
        bucket, key = _parse_s3_ref(ref)
        body = get_s3_client().get_object(Bucket=bucket, Key=key)["Body"]
        if hasattr(body, "iter_chunks"):
            for chunk in body.iter_chunks(chunk_size=chunk_size):
                if chunk:
                    yield chunk
        else:
            data = body.read()
            if data:
                yield data
        return
    with open(ref, "rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            yield chunk


def delete_file(ref: Optional[str]) -> None:
    """Delete an object from S3/R2 or local disk (no-op if missing)."""
    if not ref:
        return
    if is_s3_ref(ref):
        bucket, key = _parse_s3_ref(ref)
        try:
            get_s3_client().delete_object(Bucket=bucket, Key=key)
        except Exception as exc:
            logger.warning("Failed deleting S3 object %s: %s", ref, exc)
        return
    if os.path.exists(ref):
        try:
            os.remove(ref)
        except Exception as exc:
            logger.warning("Failed deleting local file %s: %s", ref, exc)


def generate_presigned_url(ref: str, expires_in: int = 300) -> str:
    """Create a short-lived signed URL for private S3/R2 objects."""
    bucket, key = _parse_s3_ref(ref)
    return get_s3_client().generate_presigned_url(
        "get_object",
        Params={"Bucket": bucket, "Key": key},
        ExpiresIn=expires_in,
    )


def check_storage_ready() -> tuple[bool, str]:
    """Health check for active storage backend."""
    settings = get_settings()
    if settings.storage_backend == "s3":
        if not settings.s3_bucket:
            return False, "error"
        try:
            get_s3_client().head_bucket(Bucket=settings.s3_bucket)
            return True, "ok (s3)"
        except Exception as exc:
            logger.warning("S3 readiness check failed: %s", exc)
            return False, "error (s3)"

    audio_ok = os.path.exists(settings.audio_storage_path) and os.access(settings.audio_storage_path, os.W_OK)
    return audio_ok, ("ok" if audio_ok else "error")
