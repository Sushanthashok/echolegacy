"""Tests for Phase 4: PostgreSQL URL normalization, S3/R2 storage backend, health checks, and DB migration."""
import io
import zipfile
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.config import get_settings, normalize_database_url
from app.database import Base
from app.models.family import Family
from app.models.user import User, UserRole
from app.services import storage_service
from scripts.migrate_sqlite_to_postgres import migrate_database


class FakeS3Body:
    def __init__(self, data: bytes):
        self._data = data

    def read(self) -> bytes:
        return self._data


class FakeS3Client:
    """In-memory mock of boto3 S3/R2 client."""

    def __init__(self):
        self.objects: dict[tuple[str, str], dict] = {}
        self.head_bucket_calls: list[str] = []

    def put_object(self, Bucket: str, Key: str, Body: bytes, ContentType: str = "application/octet-stream"):
        self.objects[(Bucket, Key)] = {"body": Body, "content_type": ContentType}

    def head_object(self, Bucket: str, Key: str):
        if (Bucket, Key) not in self.objects:
            raise KeyError(f"Missing {Bucket}/{Key}")
        return {"ContentLength": len(self.objects[(Bucket, Key)]["body"])}

    def get_object(self, Bucket: str, Key: str):
        if (Bucket, Key) not in self.objects:
            raise KeyError(f"Missing {Bucket}/{Key}")
        return {"Body": FakeS3Body(self.objects[(Bucket, Key)]["body"])}

    def delete_object(self, Bucket: str, Key: str):
        self.objects.pop((Bucket, Key), None)

    def generate_presigned_url(self, ClientMethod: str, Params: dict, ExpiresIn: int = 300) -> str:
        return f"https://r2.example.com/{Params['Bucket']}/{Params['Key']}?X-Amz-Expires={ExpiresIn}"

    def head_bucket(self, Bucket: str):
        self.head_bucket_calls.append(Bucket)
        return {}


def _reg(client, email: str, name: str, invite_code: str = None):
    payload = {"email": email, "name": name, "password": "password123"}
    if invite_code:
        payload["invite_code"] = invite_code
    assert client.post("/auth/register", json=payload).status_code == 201
    return client.post("/auth/login", json={"email": email, "password": "password123"}).json()


def test_postgres_url_normalization():
    assert normalize_database_url("postgres://u:p@host:5432/db") == "postgresql://u:p@host:5432/db"
    assert normalize_database_url("postgresql://u:p@host:5432/db") == "postgresql://u:p@host:5432/db"
    assert normalize_database_url("sqlite:///./echolegacy.db") == "sqlite:///./echolegacy.db"


def test_health_ready_checks_db_and_storage(client):
    res = client.get("/health/ready")
    assert res.status_code == 200
    assert res.json()["status"] == "ready"
    assert res.json()["database"] == "ok"

    with patch("app.main.check_database_connection", return_value=False):
        unhealthy = client.get("/health/ready")
        assert unhealthy.status_code == 503
        assert unhealthy.json()["status"] == "unhealthy"
        assert unhealthy.json()["database"] == "error"


def test_s3_storage_media_audio_and_export(client):
    fake_s3 = FakeS3Client()
    settings = get_settings()

    admin = _reg(client, "s3admin@prod.test", "Parvati")
    ad_hdr = {"Authorization": f"Bearer {admin['access_token']}"}
    fam = client.post("/families", json={"name": "R2 Cloud Family"}, headers=ad_hdr).json()
    fam_hdr = {**ad_hdr, "X-Family-Id": fam["id"]}

    outsider = _reg(client, "s3out@prod.test", "Stranger")
    out_hdr = {"Authorization": f"Bearer {outsider['access_token']}"}

    orig_backend = settings.storage_backend
    orig_bucket = settings.s3_bucket
    orig_presign = settings.s3_use_presigned_urls

    try:
        settings.storage_backend = "s3"
        settings.s3_bucket = "echolegacy-prod-bucket"
        settings.s3_use_presigned_urls = False

        with patch("app.services.storage_service.get_s3_client", return_value=fake_s3), \
             patch("app.api.sessions._speech_to_text_available", return_value=False):
            # 1. Ready check hits S3 head_bucket
            ready_res = client.get("/health/ready")
            assert ready_res.status_code == 200
            assert ready_res.json()["storage"] == "ok (s3)"
            assert "echolegacy-prod-bucket" in fake_s3.head_bucket_calls

            # 2. Upload media -> stored in S3 bucket
            up = client.post(
                f"/families/{fam['id']}/media",
                files={"file": ("grandma.png", b"\x89PNG\r\n\x1a\nFAKEPNGDATA1234", "image/png")},
                data={"title": "Grandmother Portrait"},
                headers=fam_hdr,
            )
            assert up.status_code == 201
            mid = up.json()["id"]
            assert any(k.startswith(f"media/family_{fam['id']}_{mid}") for (_, k) in fake_s3.objects)

            # 3. Family member can fetch media via backend proxy; outsider blocked
            got = client.get(f"/media/{mid}/file", headers=ad_hdr)
            assert got.status_code == 200
            assert got.content == b"\x89PNG\r\n\x1a\nFAKEPNGDATA1234"
            assert client.get(f"/media/{mid}/file", headers=out_hdr).status_code == 403

            # 4. Presigned redirect mode works cleanly
            settings.s3_use_presigned_urls = True
            redir = client.get(f"/media/{mid}/file", headers=ad_hdr, follow_redirects=False)
            assert redir.status_code == 307
            assert redir.headers["location"].startswith("https://r2.example.com/echolegacy-prod-bucket/")
            settings.s3_use_presigned_urls = False

            # 5. Story audio chunk -> stored in S3, streamed back & included in ZIP export
            sess = client.post("/sessions", json={"life_stage": "childhood", "permission": "all_family"}, headers=fam_hdr).json()
            sid = sess["story_id"]
            assert client.post(f"/sessions/{sess['id']}/consent", headers=fam_hdr).status_code == 200
            ans = client.post(
                f"/sessions/{sess['id']}/answer",
                files={"audio": ("clip.webm", b"\x1a\x45\xdf\xa3FAKE_WEBM_AUDIO", "audio/webm")},
                data={"question": "Tell me about your childhood home."},
                headers=fam_hdr,
            )
            assert ans.status_code == 200
            assert client.post(f"/sessions/{sess['id']}/complete", headers=fam_hdr).status_code == 200

            audio_resp = client.get(f"/stories/{sid}/audio", headers=ad_hdr)
            assert audio_resp.status_code == 200
            assert audio_resp.content == b"\x1a\x45\xdf\xa3FAKE_WEBM_AUDIO"

            zip_resp = client.get(f"/stories/{sid}/export", headers=ad_hdr)
            assert zip_resp.status_code == 200
            with zipfile.ZipFile(io.BytesIO(zip_resp.content)) as zf:
                names = zf.namelist()
                assert "transcript.txt" in names
                assert "metadata.json" in names
                assert any(n.endswith(".webm") for n in names)

            # 6. Deleting media & story removes S3 objects
            assert client.delete(f"/media/{mid}", headers=fam_hdr).status_code == 204
            assert not any(k.startswith(f"media/family_{fam['id']}_{mid}") for (_, k) in fake_s3.objects)

            assert client.delete(f"/stories/{sid}", headers=fam_hdr).status_code == 204
            assert len(fake_s3.objects) == 0
    finally:
        settings.storage_backend = orig_backend
        settings.s3_bucket = orig_bucket
        settings.s3_use_presigned_urls = orig_presign


def test_sqlite_to_postgres_migration_utility_is_idempotent(tmp_path):
    src_db = tmp_path / "src.db"
    dst_db = tmp_path / "dst.db"
    src_url = f"sqlite:///{src_db.as_posix()}"
    dst_url = f"sqlite:///{dst_db.as_posix()}"

    src_engine = create_engine(src_url)
    Base.metadata.create_all(bind=src_engine)
    with Session(src_engine) as db:
        u = User(
            id="u-mig-1",
            email="mig@example.com",
            name="Migrated User",
            password_hash="hashed",
            role=UserRole.storyteller,
        )
        db.add(u)
        db.flush()
        f = Family(
            id="f-mig-1",
            name="Migrated Family",
            invite_code="MIGRATE1",
            created_by="u-mig-1",
        )
        db.add(f)
        db.commit()

    first_run = migrate_database(src_url, dst_url)
    assert first_run["users"] == 1
    assert first_run["families"] == 1

    # Re-running migration skips existing primary keys cleanly
    second_run = migrate_database(src_url, dst_url)
    assert second_run["users"] == 0
    assert second_run["families"] == 0
