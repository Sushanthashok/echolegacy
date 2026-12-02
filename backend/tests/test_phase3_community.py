"""Tests for Phase 3: story comments, reporting, chronological family timeline, and family tree."""


def _reg(client, email: str, name: str, invite_code: str = None):
    payload = {"email": email, "name": name, "password": "password123"}
    if invite_code:
        payload["invite_code"] = invite_code
    assert client.post("/auth/register", json=payload).status_code == 201
    return client.post("/auth/login", json={"email": email, "password": "password123"}).json()


def test_comments_and_reporting_workflow(client):
    admin = _reg(client, "admin@com.test", "Suresh")
    ad_hdr = {"Authorization": f"Bearer {admin['access_token']}"}
    fam = client.post("/families", json={"name": "Community Family"}, headers=ad_hdr).json()
    ad_fam_hdr = {**ad_hdr, "X-Family-Id": fam["id"]}

    ravi = _reg(client, "ravi@com.test", "Ravi", invite_code=fam["invite_code"])
    r_hdr = {"Authorization": f"Bearer {ravi['access_token']}", "X-Family-Id": fam["id"]}

    outsider = _reg(client, "out@com.test", "Outsider")
    o_hdr = {"Authorization": f"Bearer {outsider['access_token']}"}

    sess = client.post("/sessions", json={"life_stage": "childhood", "permission": "all_family"}, headers=ad_fam_hdr).json()
    sid = sess["story_id"]
    client.post(f"/sessions/{sess['id']}/consent", headers=ad_fam_hdr)
    client.post(f"/sessions/{sess['id']}/complete", headers=ad_fam_hdr)
    client.patch(f"/stories/{sid}", json={"title": "Old Village", "timeline_year": "1975"}, headers=ad_fam_hdr)

    # Ravi comments on Suresh's story
    c = client.post(f"/stories/{sid}/comments", json={"content": "I remember this day too!"}, headers=r_hdr)
    assert c.status_code == 201
    assert c.json()["author_name"] == "Ravi"

    # Outsider cannot read or comment
    assert client.get(f"/stories/{sid}/comments", headers=o_hdr).status_code == 403
    assert client.post(f"/stories/{sid}/comments", json={"content": "Spam"}, headers=o_hdr).status_code == 403

    # Ravi reports story; Suresh resolves and hides it
    rep = client.post(f"/stories/{sid}/report", json={"reason": "Contains wrong year"}, headers=r_hdr)
    assert rep.status_code == 201
    rid = rep.json()["id"]

    q = client.get(f"/families/{fam['id']}/moderation", headers=ad_fam_hdr).json()
    assert any(r["id"] == rid for r in q["reports"])

    res = client.post(f"/reports/{rid}/resolve", json={"status": "resolved", "moderate_action": "hide"}, headers=ad_fam_hdr)
    assert res.status_code == 200
    assert client.get(f"/stories/{sid}", headers=r_hdr).status_code == 403


def test_chronological_family_timeline_and_tree(client):
    owner = _reg(client, "owner@tl.test", "Grandfather")
    hdr = {"Authorization": f"Bearer {owner['access_token']}"}
    fam = client.post("/families", json={"name": "Timeline Family"}, headers=hdr).json()
    fam_hdr = {**hdr, "X-Family-Id": fam["id"]}

    outsider = _reg(client, "stranger@tl.test", "Stranger")
    s_hdr = {"Authorization": f"Bearer {outsider['access_token']}"}

    # Add two milestones out of chronological order
    m2 = client.post(f"/families/{fam['id']}/milestones", json={"year": 1990, "title": "Family Moved to City", "category": "Migration"}, headers=fam_hdr)
    m1 = client.post(f"/families/{fam['id']}/milestones", json={"year": 1950, "title": "Grandfather's Birth", "category": "Birth"}, headers=fam_hdr)
    assert m1.status_code == 201 and m2.status_code == 201

    # Add a story in 1975
    sess = client.post("/sessions", json={"life_stage": "family", "permission": "all_family"}, headers=fam_hdr).json()
    sid = sess["story_id"]
    client.post(f"/sessions/{sess['id']}/consent", headers=fam_hdr)
    client.post(f"/sessions/{sess['id']}/complete", headers=fam_hdr)
    client.patch(f"/stories/{sid}", json={"title": "Wedding in 1975", "timeline_year": "1975"}, headers=fam_hdr)

    tl = client.get(f"/families/{fam['id']}/timeline", headers=fam_hdr)
    assert tl.status_code == 200
    years = [item["year"] for item in tl.json()]
    assert years == [1950, 1975, 1990]

    # Family Tree nodes & import
    n1 = client.post(f"/families/{fam['id']}/tree", json={
        "name": "Raghavan", "relationship_label": "Grandfather", "generation_level": -2, "birth_year": "1950"
    }, headers=fam_hdr)
    assert n1.status_code == 201
    imp = client.post(f"/families/{fam['id']}/tree/import", headers=fam_hdr)
    assert imp.status_code == 200
    tree = client.get(f"/families/{fam['id']}/tree", headers=fam_hdr).json()
    assert len(tree) >= 2

    # Strict cross-family isolation
    assert client.get(f"/families/{fam['id']}/timeline", headers=s_hdr).status_code == 403
    assert client.get(f"/families/{fam['id']}/tree", headers=s_hdr).status_code == 403
