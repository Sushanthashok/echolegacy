"""Tests for session lifecycle, story creation, search, and permissions."""
import io
import pytest


# ── Sessions ──────────────────────────────────────────────────────────────────

def test_create_session(client, storyteller_token):
    resp = client.post(
        "/sessions",
        json={"life_stage": "childhood"},
        headers={"Authorization": f"Bearer {storyteller_token}"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["status"] == "pending_consent"
    assert data["current_question"]
    return data


def test_record_consent(client, storyteller_token):
    session = client.post(
        "/sessions",
        json={"life_stage": "childhood"},
        headers={"Authorization": f"Bearer {storyteller_token}"},
    ).json()

    resp = client.post(
        f"/sessions/{session['id']}/consent",
        headers={"Authorization": f"Bearer {storyteller_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "active"
    assert resp.json()["first_question"]


def test_skip_question(client, storyteller_token):
    session = client.post(
        "/sessions",
        json={"life_stage": "family"},
        headers={"Authorization": f"Bearer {storyteller_token}"},
    ).json()
    client.post(f"/sessions/{session['id']}/consent",
                headers={"Authorization": f"Bearer {storyteller_token}"})

    resp = client.post(
        f"/sessions/{session['id']}/skip",
        headers={"Authorization": f"Bearer {storyteller_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["skipped"] is True
    assert resp.json()["next_question"]


def test_complete_session(client, storyteller_token):
    session = client.post(
        "/sessions",
        json={"life_stage": "lessons"},
        headers={"Authorization": f"Bearer {storyteller_token}"},
    ).json()
    client.post(f"/sessions/{session['id']}/consent",
                headers={"Authorization": f"Bearer {storyteller_token}"})

    resp = client.post(
        f"/sessions/{session['id']}/complete",
        headers={"Authorization": f"Bearer {storyteller_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "completed"


def test_session_access_denied_for_other_storyteller(client, storyteller_token):
    session = client.post(
        "/sessions",
        json={"life_stage": "childhood"},
        headers={"Authorization": f"Bearer {storyteller_token}"},
    ).json()

    # Register second storyteller
    client.post("/auth/register", json={
        "email": "other_storyteller@test.com",
        "name": "Other", "password": "password123", "role": "storyteller"
    })
    other_token = client.post("/auth/login", json={
        "email": "other_storyteller@test.com", "password": "password123"
    }).json()["access_token"]

    resp = client.get(
        f"/sessions/{session['id']}",
        headers={"Authorization": f"Bearer {other_token}"},
    )
    assert resp.status_code == 403


# ── Stories ───────────────────────────────────────────────────────────────────

def test_list_stories(client, storyteller_token):
    resp = client.get("/stories", headers={"Authorization": f"Bearer {storyteller_token}"})
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_family_cannot_see_private_story(client, storyteller_token, family_token):
    # Create a private story via session
    session = client.post(
        "/sessions",
        json={"life_stage": "childhood", "permission": "private"},
        headers={"Authorization": f"Bearer {storyteller_token}"},
    ).json()
    story_id = session["story_id"]

    # Family member tries to get the story directly
    resp = client.get(
        f"/stories/{story_id}",
        headers={"Authorization": f"Bearer {family_token}"},
    )
    assert resp.status_code == 403


def test_enrich_story(client, storyteller_token):
    # Create session and complete it to get a story
    session = client.post(
        "/sessions",
        json={"life_stage": "childhood"},
        headers={"Authorization": f"Bearer {storyteller_token}"},
    ).json()
    story_id = session["story_id"]

    # Add a transcript segment first
    client.patch(
        f"/stories/{story_id}/segments",
        json=[{"index": 0, "text": "I remember growing up in the 1960s with my grandmother Mary in the garden."}],
        headers={"Authorization": f"Bearer {storyteller_token}"},
    )

    resp = client.post(
        f"/stories/{story_id}/enrich",
        headers={"Authorization": f"Bearer {storyteller_token}"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["title"]
    assert data["summary"]


def test_update_story_metadata(client, storyteller_token):
    session = client.post(
        "/sessions",
        json={"life_stage": "family"},
        headers={"Authorization": f"Bearer {storyteller_token}"},
    ).json()
    story_id = session["story_id"]

    resp = client.patch(
        f"/stories/{story_id}",
        json={"title": "My Custom Title", "keywords": ["family", "love"]},
        headers={"Authorization": f"Bearer {storyteller_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["title"] == "My Custom Title"


def test_export_story_zip(client, storyteller_token):
    session = client.post(
        "/sessions",
        json={"life_stage": "lessons"},
        headers={"Authorization": f"Bearer {storyteller_token}"},
    ).json()
    story_id = session["story_id"]

    resp = client.get(
        f"/stories/{story_id}/export",
        headers={"Authorization": f"Bearer {storyteller_token}"},
    )
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/zip"


def test_search_stories(client, storyteller_token):
    # Enrich a story so it has searchable content
    session = client.post(
        "/sessions",
        json={"life_stage": "childhood", "permission": "all_family"},
        headers={"Authorization": f"Bearer {storyteller_token}"},
    ).json()
    story_id = session["story_id"]
    client.post(
        f"/stories/{story_id}/enrich",
        headers={"Authorization": f"Bearer {storyteller_token}"},
    )
    # Update to all_family
    client.patch(
        f"/stories/{story_id}",
        json={"permission": "all_family"},
        headers={"Authorization": f"Bearer {storyteller_token}"},
    )

    resp = client.get(
        "/stories/search?q=childhood",
        headers={"Authorization": f"Bearer {storyteller_token}"},
    )
    assert resp.status_code == 200
