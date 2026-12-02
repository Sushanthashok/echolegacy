"""Tests for auth endpoints: register, login, /me, role guards."""
import pytest


def test_register_storyteller(client):
    resp = client.post("/auth/register", json={
        "email": "new_storyteller@example.com",
        "name": "New Storyteller",
        "password": "securepass",
        "role": "storyteller",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["email"] == "new_storyteller@example.com"
    assert data["role"] == "storyteller"


def test_register_duplicate_email(client):
    client.post("/auth/register", json={
        "email": "dup@example.com", "name": "A", "password": "password123", "role": "family_member"
    })
    resp = client.post("/auth/register", json={
        "email": "dup@example.com", "name": "B", "password": "password123", "role": "family_member"
    })
    assert resp.status_code == 400


def test_register_admin_forbidden(client):
    resp = client.post("/auth/register", json={
        "email": "hacker_admin@example.com",
        "name": "Hacker",
        "password": "secretpassword",
        "role": "admin",
    })
    assert resp.status_code == 403
    assert "administrative" in resp.json()["detail"].lower()


def test_register_password_too_short(client):
    resp = client.post("/auth/register", json={
        "email": "short@example.com",
        "name": "Short",
        "password": "123",
        "role": "family_member",
    })
    assert resp.status_code == 422


def test_login_success(client):
    client.post("/auth/register", json={
        "email": "login_user@example.com", "name": "Login User",
        "password": "mypassword", "role": "family_member",
    })
    resp = client.post("/auth/login", json={
        "email": "login_user@example.com", "password": "mypassword"
    })
    assert resp.status_code == 200
    assert "access_token" in resp.json()


def test_login_wrong_password(client):
    client.post("/auth/register", json={
        "email": "wrong_pass@example.com", "name": "X",
        "password": "correct123", "role": "family_member",
    })
    resp = client.post("/auth/login", json={
        "email": "wrong_pass@example.com", "password": "wrong"
    })
    assert resp.status_code == 401


def test_me_authenticated(client, storyteller_token):
    resp = client.get("/auth/me", headers={"Authorization": f"Bearer {storyteller_token}"})
    assert resp.status_code == 200
    assert resp.json()["role"] == "storyteller"


def test_me_unauthenticated(client):
    resp = client.get("/auth/me")
    assert resp.status_code == 401


def test_role_guard_storyteller_required(client, family_token):
    """Family member cannot create sessions (storyteller-only)."""
    resp = client.post(
        "/sessions",
        json={"life_stage": "childhood"},
        headers={"Authorization": f"Bearer {family_token}"},
    )
    assert resp.status_code == 403


def test_admin_audit_log_forbidden_for_family(client, family_token):
    resp = client.get("/admin/audit-log", headers={"Authorization": f"Bearer {family_token}"})
    assert resp.status_code == 403


def test_admin_audit_log_accessible_for_admin(client, admin_token):
    resp = client.get("/admin/audit-log", headers={"Authorization": f"Bearer {admin_token}"})
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
