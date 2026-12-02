"""Tests for multi-family isolation, family creation, invite codes, and member roles."""


def _register_and_login(client, email: str, name: str, password: str = "password123", invite_code: str = None):
    payload = {"email": email, "name": name, "password": password}
    if invite_code:
        payload["invite_code"] = invite_code
    reg = client.post("/auth/register", json=payload)
    assert reg.status_code == 201, reg.text
    login = client.post("/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200, login.text
    return login.json()


def test_create_family_creator_is_admin(client):
    suresh = _register_and_login(client, "suresh@kumar.test", "Suresh Kumar")
    headers = {"Authorization": f"Bearer {suresh['access_token']}"}

    resp = client.post("/families", json={
        "name": "Kumar Family",
        "description": "Our family archive",
        "location": "Chennai",
    }, headers=headers)
    assert resp.status_code == 201
    fam = resp.json()
    assert fam["name"] == "Kumar Family"
    assert fam["my_role"] == "admin"
    assert fam["is_primary_owner"] is True
    assert fam["invite_code"]


def test_multi_family_strict_isolation(client):
    # Family A: Kumar Family (Suresh + Ravi)
    suresh = _register_and_login(client, "suresh2@kumar.test", "Suresh")
    s_headers = {"Authorization": f"Bearer {suresh['access_token']}"}
    kumar = client.post("/families", json={"name": "Kumar Family"}, headers=s_headers).json()

    ravi = _register_and_login(client, "ravi@kumar.test", "Ravi", invite_code=kumar["invite_code"])
    r_headers = {"Authorization": f"Bearer {ravi['access_token']}", "X-Family-Id": kumar["id"]}

    # Family B: Sharma Family (Anita)
    anita = _register_and_login(client, "anita@sharma.test", "Anita Sharma")
    a_headers = {"Authorization": f"Bearer {anita['access_token']}"}
    sharma = client.post("/families", json={"name": "Sharma Family"}, headers=a_headers).json()
    a_fam_headers = {"Authorization": f"Bearer {anita['access_token']}", "X-Family-Id": sharma["id"]}

    # Ravi creates and completes an all_family story inside Kumar Family
    sess = client.post(
        "/sessions",
        json={"life_stage": "childhood", "permission": "all_family", "family_id": kumar["id"]},
        headers=r_headers,
    ).json()
    story_id = sess["story_id"]
    client.post(f"/sessions/{sess['id']}/consent", headers=r_headers)
    client.post(f"/sessions/{sess['id']}/complete", headers=r_headers)
    client.patch(f"/stories/{story_id}", json={"title": "Kumar Childhood"}, headers=r_headers)

    # Suresh (Kumar Family) CAN see and search Kumar Childhood
    kumar_portal = client.get("/stories?portal=true", headers={"Authorization": f"Bearer {suresh['access_token']}", "X-Family-Id": kumar["id"]})
    assert kumar_portal.status_code == 200
    assert any(s["id"] == story_id for s in kumar_portal.json())

    # Anita (Sharma Family) CANNOT see, search, get, export, or create sessions in Kumar Family
    sharma_portal = client.get("/stories?portal=true", headers=a_fam_headers)
    assert sharma_portal.status_code == 200
    assert all(s["id"] != story_id for s in sharma_portal.json())

    assert client.get(f"/stories/{story_id}", headers=a_headers).status_code == 403
    assert client.get(f"/stories/{story_id}/export", headers=a_headers).status_code == 403
    assert client.get("/stories?portal=true", headers={"Authorization": f"Bearer {anita['access_token']}", "X-Family-Id": kumar["id"]}).status_code == 403
    assert client.post("/sessions", json={"life_stage": "childhood", "family_id": kumar["id"]}, headers=a_headers).status_code == 403


def test_user_can_join_multiple_families_and_switch(client):
    owner1 = _register_and_login(client, "o1@fam.test", "Owner One")
    f1 = client.post("/families", json={"name": "Alpha Family"}, headers={"Authorization": f"Bearer {owner1['access_token']}"}).json()

    owner2 = _register_and_login(client, "o2@fam.test", "Owner Two")
    f2 = client.post("/families", json={"name": "Beta Family"}, headers={"Authorization": f"Bearer {owner2['access_token']}"}).json()

    # Guest joins both families
    guest = _register_and_login(client, "guest@fam.test", "Guest User")
    g_headers = {"Authorization": f"Bearer {guest['access_token']}"}
    assert client.post("/families/join", json={"code": f1["invite_code"]}, headers=g_headers).status_code == 200
    assert client.post("/families/join", json={"code": f2["invite_code"]}, headers=g_headers).status_code == 200

    my_fams = client.get("/families/my", headers=g_headers).json()
    assert len(my_fams) == 2
    assert {f["name"] for f in my_fams} == {"Alpha Family", "Beta Family"}


def test_invitation_token_and_role_permissions(client):
    admin_u = _register_and_login(client, "fadmin@fam.test", "Fam Admin")
    ad_headers = {"Authorization": f"Bearer {admin_u['access_token']}"}
    fam = client.post("/families", json={"name": "Patel Family"}, headers=ad_headers).json()

    # Create a moderator invitation token
    inv = client.post(
        f"/families/{fam['id']}/invitations",
        json={"invited_email": "priya@fam.test", "role": "moderator"},
        headers=ad_headers,
    )
    assert inv.status_code == 201
    token = inv.json()["token"]

    # Preview works without auth
    preview = client.get(f"/families/invite-preview/{token}")
    assert preview.status_code == 200
    assert preview.json()["family_name"] == "Patel Family"

    # Priya joins using the invitation token
    priya = _register_and_login(client, "priya@fam.test", "Priya Patel", invite_code=token)
    p_headers = {"Authorization": f"Bearer {priya['access_token']}"}
    priya_fams = client.get("/families/my", headers=p_headers).json()
    assert priya_fams[0]["my_role"] == "moderator"

    # Regular member cannot invite others or rotate code
    meena = _register_and_login(client, "meena@fam.test", "Meena Patel", invite_code=fam["invite_code"])
    m_headers = {"Authorization": f"Bearer {meena['access_token']}"}
    assert client.post(f"/families/{fam['id']}/invitations", json={}, headers=m_headers).status_code == 403
    assert client.post(f"/families/{fam['id']}/rotate-code", headers=m_headers).status_code == 403


def test_delete_family_by_primary_owner_and_cleanup(client):
    owner = _register_and_login(client, "delowner@fam.test", "Owner")
    o_hdr = {"Authorization": f"Bearer {owner['access_token']}"}
    fam = client.post("/families", json={"name": "Temp Family"}, headers=o_hdr).json()
    fam_hdr = {**o_hdr, "X-Family-Id": fam["id"]}

    member = _register_and_login(client, "delmem@fam.test", "Member", invite_code=fam["invite_code"])
    m_hdr = {"Authorization": f"Bearer {member['access_token']}"}

    # Create a story and milestone inside Temp Family
    sess = client.post("/sessions", json={"life_stage": "childhood", "permission": "all_family"}, headers=fam_hdr).json()
    sid = sess["story_id"]
    assert client.post(
        f"/families/{fam['id']}/milestones",
        json={"year": 1995, "title": "Temp Milestone", "category": "Milestone"},
        headers=fam_hdr,
    ).status_code == 201

    # Non-owner member cannot delete the family
    assert client.delete(f"/families/{fam['id']}", headers=m_hdr).status_code == 403

    # Primary owner deletes the family
    assert client.delete(f"/families/{fam['id']}", headers=o_hdr).status_code == 204
    assert client.get("/families/my", headers=o_hdr).json() == []
    assert client.get("/families/my", headers=m_hdr).json() == []

    # Story is preserved privately for its storyteller, detached from the deleted family
    story_res = client.get(f"/stories/{sid}", headers=o_hdr)
    assert story_res.status_code == 200
    assert story_res.json()["family_id"] is None
    assert story_res.json()["permission"] == "private"
