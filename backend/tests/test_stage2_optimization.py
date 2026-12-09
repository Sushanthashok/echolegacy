"""Tests for Stage 2: Alembic fresh migration, pagination, batched queries, X-Request-Id, and S3 streaming."""
import os
import subprocess
import sys

from sqlalchemy import create_engine, inspect


def _reg_and_login(client, email: str, name: str, invite_code: str = None):
    payload = {"email": email, "name": name, "password": "strongpassword123"}
    if invite_code:
        payload["invite_code"] = invite_code
    assert client.post("/auth/register", json=payload).status_code == 201
    return client.post("/auth/login", json={"email": email, "password": "strongpassword123"}).json()


def test_alembic_upgrade_head_on_empty_database(tmp_path):
    db_file = tmp_path / "fresh_alembic.db"
    backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env = os.environ.copy()
    env["DATABASE_URL"] = f"sqlite:///{db_file.as_posix()}"
    env["APP_ENV"] = "test"

    res = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=backend_dir,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, f"Alembic failed: {res.stderr}"

    engine = create_engine(env["DATABASE_URL"])
    insp = inspect(engine)
    tables = set(insp.get_table_names())
    assert {"users", "families", "stories", "media", "comments", "reports", "family_milestones", "family_tree_nodes"} <= tables
    story_indexes = {i["name"] for i in insp.get_indexes("stories")}
    assert "ix_stories_fam_status_mod" in story_indexes


def test_request_id_header_and_pagination(client, admin_token):
    u = _reg_and_login(client, "pag@stage2.test", "Pag User")
    hdr = {"Authorization": f"Bearer {u['access_token']}"}
    fam = client.post("/families", json={"name": "Pagination Family"}, headers=hdr).json()
    fam_hdr = {**hdr, "X-Family-Id": fam["id"]}

    # Request ID header present on responses
    health = client.get("/health")
    assert health.status_code == 200
    assert "x-request-id" in health.headers

    # Timeline pagination works
    for yr in (1970, 1980, 1990):
        assert client.post(
            f"/families/{fam['id']}/milestones",
            json={"year": yr, "title": f"Milestone {yr}", "category": "Milestone"},
            headers=fam_hdr,
        ).status_code == 201

    page1 = client.get(f"/families/{fam['id']}/timeline?skip=0&limit=2", headers=fam_hdr)
    page2 = client.get(f"/families/{fam['id']}/timeline?skip=2&limit=2", headers=fam_hdr)
    assert page1.status_code == 200 and len(page1.json()) == 2
    assert page2.status_code == 200 and len(page2.json()) == 1

    # Admin users pagination works
    users_p = client.get("/admin/users?limit=1&offset=0", headers={"Authorization": f"Bearer {admin_token}"})
    assert users_p.status_code == 200
    assert len(users_p.json()) == 1


def test_admin_delete_all_blocked_in_production(client, admin_token, monkeypatch):
    from app.api import admin as admin_api

    class ProdSettings:
        app_env = "production"

    monkeypatch.setattr(admin_api, "get_settings", lambda: ProdSettings())
    monkeypatch.delenv("ALLOW_ADMIN_PURGE_ALL", raising=False)

    res = client.delete(
        "/admin/delete-all-data",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res.status_code == 403


def test_mobile_mp4_audio_upload_and_followup_resilience(client, monkeypatch):
    from app.ai.interview_engine import InterviewEngine

    u = _reg_and_login(client, "mobile@stage2.test", "Mobile User")
    hdr = {"Authorization": f"Bearer {u['access_token']}"}
    fam = client.post("/families", json={"name": "Mobile Test Family"}, headers=hdr).json()
    fam_hdr = {**hdr, "X-Family-Id": fam["id"]}

    sess = client.post("/sessions", json={"life_stage": "childhood"}, headers=fam_hdr).json()
    assert client.post(f"/sessions/{sess['id']}/consent", headers=fam_hdr).status_code == 200

    async def boom(*_args, **_kwargs):
        raise RuntimeError("Simulated LLM outage")

    monkeypatch.setattr(InterviewEngine, "next_question", boom)

    mp4_bytes = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom" + b"\x00" * 64
    ans = client.post(
        f"/sessions/{sess['id']}/answer",
        data={"question": "Tell me about childhood"},
        files={"audio": ("recording.mp4", mp4_bytes, "audio/mp4")},
        headers=fam_hdr,
    )
    assert ans.status_code == 200
    body = ans.json()
    assert body["next_question"]

    comp = client.post(f"/sessions/{sess['id']}/complete", headers=fam_hdr)
    assert comp.status_code == 200
    story_id = comp.json()["story_id"]

    audio_res = client.get(f"/stories/{story_id}/audio?token={u['media_token']}")
    assert audio_res.status_code == 200
    assert audio_res.headers.get("content-type", "").startswith("audio/mp4")
