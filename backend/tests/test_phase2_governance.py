"""Tests for Phase 2: member governance, moderation workflow, recoverable trash, selected_family picker, and media."""
import io


def _reg(client, email: str, name: str, invite_code: str = None):
    payload = {"email": email, "name": name, "password": "password123"}
    if invite_code:
        payload["invite_code"] = invite_code
    assert client.post("/auth/register", json=payload).status_code == 201
    return client.post("/auth/login", json={"email": email, "password": "password123"}).json()


def test_role_management_removal_and_legacy_transfer(client):
    owner = _reg(client, "owner@gov.test", "Suresh")
    o_hdr = {"Authorization": f"Bearer {owner['access_token']}"}
    fam = client.post("/families", json={"name": "Gov Family"}, headers=o_hdr).json()

    ravi = _reg(client, "ravi@gov.test", "Ravi", invite_code=fam["invite_code"])
    arun = _reg(client, "arun@gov.test", "Arun", invite_code=fam["invite_code"])

    # Promote Ravi to moderator
    r1 = client.patch(
        f"/families/{fam['id']}/members/{ravi['user_id']}/role",
        json={"role": "moderator"},
        headers=o_hdr,
    )
    assert r1.status_code == 200
    assert r1.json()["role"] == "moderator"

    # Transfer primary ownership to Ravi
    tr = client.post(
        f"/families/{fam['id']}/transfer-ownership",
        json={"new_owner_user_id": ravi["user_id"]},
        headers=o_hdr,
    )
    assert tr.status_code == 200

    # New primary owner Ravi can remove Arun
    r_hdr = {"Authorization": f"Bearer {ravi['access_token']}"}
    rem = client.delete(f"/families/{fam['id']}/members/{arun['user_id']}", headers=r_hdr)
    assert rem.status_code == 204


def test_moderation_hide_notify_appeal_and_restore(client):
    admin = _reg(client, "suresh@mod.test", "Suresh")
    ad_hdr = {"Authorization": f"Bearer {admin['access_token']}"}
    fam = client.post("/families", json={"name": "Mod Family"}, headers=ad_hdr).json()
    ad_fam_hdr = {**ad_hdr, "X-Family-Id": fam["id"]}

    ravi = _reg(client, "ravi@mod.test", "Ravi", invite_code=fam["invite_code"])
    r_hdr = {"Authorization": f"Bearer {ravi['access_token']}", "X-Family-Id": fam["id"]}

    priya = _reg(client, "priya@mod.test", "Priya", invite_code=fam["invite_code"])
    p_hdr = {"Authorization": f"Bearer {priya['access_token']}", "X-Family-Id": fam["id"]}

    # Ravi creates & publishes a story
    sess = client.post("/sessions", json={"life_stage": "childhood", "permission": "all_family"}, headers=r_hdr).json()
    sid = sess["story_id"]
    client.post(f"/sessions/{sess['id']}/consent", headers=r_hdr)
    client.post(f"/sessions/{sess['id']}/complete", headers=r_hdr)
    client.patch(f"/stories/{sid}", json={"title": "Ravi Story"}, headers=r_hdr)

    # Visible to Priya initially
    assert any(s["id"] == sid for s in client.get("/stories?portal=true", headers=p_hdr).json())

    # Admin hides the story
    h_resp = client.post(
        f"/stories/{sid}/moderate",
        json={"action": "hide", "reason": "Needs family context update"},
        headers=ad_fam_hdr,
    )
    assert h_resp.status_code == 200
    assert h_resp.json()["moderation_status"] == "hidden"

    # Hidden from Priya in portal & direct GET
    assert all(s["id"] != sid for s in client.get("/stories?portal=true", headers=p_hdr).json())
    assert client.get(f"/stories/{sid}", headers=p_hdr).status_code == 403

    # Ravi received a notification
    ravi_notifs = client.get("/notifications", headers=r_hdr).json()
    assert ravi_notifs["unread_count"] >= 1
    assert "hidden" in ravi_notifs["items"][0]["message"].lower()

    # Ravi requests a review
    rev = client.post(
        f"/stories/{sid}/moderate",
        json={"action": "request_review", "reason": "I updated the names"},
        headers=r_hdr,
    )
    assert rev.status_code == 200
    assert rev.json()["moderation_status"] == "review_requested"

    # Admin sees it in moderation queue and restores it
    queue = client.get(f"/families/{fam['id']}/moderation", headers=ad_fam_hdr).json()
    assert any(s["id"] == sid for s in queue["flagged_stories"])
    assert len(queue["logs"]) >= 2

    res = client.post(f"/stories/{sid}/moderate", json={"action": "restore"}, headers=ad_fam_hdr)
    assert res.status_code == 200
    assert res.json()["moderation_status"] == "active"

    # Visible to Priya again
    assert any(s["id"] == sid for s in client.get("/stories?portal=true", headers=p_hdr).json())


def test_selected_family_picker_isolation(client):
    admin = _reg(client, "a@sel.test", "Author")
    a_hdr = {"Authorization": f"Bearer {admin['access_token']}"}
    fam = client.post("/families", json={"name": "Select Family"}, headers=a_hdr).json()
    a_fam_hdr = {**a_hdr, "X-Family-Id": fam["id"]}

    m1 = _reg(client, "m1@sel.test", "Member 1", invite_code=fam["invite_code"])
    m2 = _reg(client, "m2@sel.test", "Member 2", invite_code=fam["invite_code"])

    sess = client.post("/sessions", json={"life_stage": "family", "permission": "selected_family"}, headers=a_fam_hdr).json()
    sid = sess["story_id"]
    client.post(f"/sessions/{sess['id']}/consent", headers=a_fam_hdr)
    client.post(f"/sessions/{sess['id']}/complete", headers=a_fam_hdr)

    # Share ONLY with Member 1
    upd = client.patch(
        f"/stories/{sid}",
        json={"title": "Secret for M1", "permission": "selected_family", "allowed_user_ids": [m1["user_id"]]},
        headers=a_fam_hdr,
    )
    assert upd.status_code == 200
    assert upd.json()["allowed_user_ids"] == [m1["user_id"]]

    m1_hdr = {"Authorization": f"Bearer {m1['access_token']}", "X-Family-Id": fam["id"]}
    m2_hdr = {"Authorization": f"Bearer {m2['access_token']}", "X-Family-Id": fam["id"]}

    assert client.get(f"/stories/{sid}", headers=m1_hdr).status_code == 200
    assert client.get(f"/stories/{sid}", headers=m2_hdr).status_code == 403


def test_family_media_upload_and_isolation(client):
    u1 = _reg(client, "u1@media.test", "U1")
    h1 = {"Authorization": f"Bearer {u1['access_token']}"}
    fam1 = client.post("/families", json={"name": "Photo Family 1"}, headers=h1).json()

    u2 = _reg(client, "u2@media.test", "U2")
    h2 = {"Authorization": f"Bearer {u2['access_token']}"}
    client.post("/families", json={"name": "Photo Family 2"}, headers=h2)

    img_bytes = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
    up = client.post(
        f"/families/{fam1['id']}/media",
        files={"file": ("grandpa.png", io.BytesIO(img_bytes), "image/png")},
        data={"title": "Grandpa 1972", "caption": "On the porch"},
        headers=h1,
    )
    assert up.status_code == 201
    mid = up.json()["id"]

    # Fam 1 member can list & fetch file
    assert len(client.get(f"/families/{fam1['id']}/media", headers=h1).json()) == 1
    assert client.get(f"/media/{mid}/file", headers=h1).status_code == 200

    # Fam 2 outsider gets 403
    assert client.get(f"/families/{fam1['id']}/media", headers=h2).status_code == 403
    assert client.get(f"/media/{mid}/file", headers=h2).status_code == 403
