"""Tests for Stage 1 Security Hardening: secrets guard, SVG XSS block, scoped media tokens, refresh, CSP & rate limits."""
import io
import os
import pytest
from fastapi import HTTPException

from app.config import Settings
from app.middleware.rate_limit import InMemoryRateLimiter


def _reg_and_login(client, email: str, name: str):
    reg = client.post(
        "/auth/register",
        json={"email": email, "name": name, "password": "strongpassword123"},
    )
    assert reg.status_code == 201
    login = client.post(
        "/auth/login",
        json={"email": email, "password": "strongpassword123"},
    )
    assert login.status_code == 200
    return login.json()


def test_production_secret_validation_rejects_defaults():
    bad = Settings(app_env="production")
    with pytest.raises(RuntimeError):
        bad.validate_production_secrets()

    short_jwt = Settings(
        app_env="production",
        app_secret_key="a" * 40,
        jwt_secret_key="too-short",
    )
    with pytest.raises(RuntimeError):
        short_jwt.validate_production_secrets()

    good = Settings(
        app_env="production",
        app_secret_key="x" * 40,
        jwt_secret_key="y" * 40,
    )
    good.validate_production_secrets()


def test_svg_and_spoofed_image_uploads_blocked(client):
    u = _reg_and_login(client, "secupload@test.com", "Uploader")
    hdr = {"Authorization": f"Bearer {u['access_token']}"}
    fam = client.post("/families", json={"name": "Secure Family"}, headers=hdr).json()

    # SVG XSS payload rejected
    svg_res = client.post(
        f"/families/{fam['id']}/media",
        files={"file": ("evil.svg", io.BytesIO(b"<svg><script>alert(1)</script></svg>"), "image/svg+xml")},
        headers=hdr,
    )
    assert svg_res.status_code == 415

    # HTML/JS spoofed as image/png rejected by magic-byte check
    spoof_res = client.post(
        f"/families/{fam['id']}/media",
        files={"file": ("fake.png", io.BytesIO(b"<html><script>alert(1)</script></html>"), "image/png")},
        headers=hdr,
    )
    assert spoof_res.status_code == 415


def test_scoped_media_tokens_and_refresh_flow(client):
    u = _reg_and_login(client, "sectoken@test.com", "Token User")
    access_token = u["access_token"]
    refresh_token = u["refresh_token"]
    media_token = u["media_token"]
    hdr = {"Authorization": f"Bearer {access_token}"}

    fam = client.post("/families", json={"name": "Token Family"}, headers=hdr).json()
    up = client.post(
        f"/families/{fam['id']}/media",
        files={"file": ("photo.png", io.BytesIO(b"\x89PNG\r\n\x1a\nVALIDPNG"), "image/png")},
        headers=hdr,
    )
    assert up.status_code == 201
    mid = up.json()["id"]

    # Full access JWT is rejected in ?token= query URL
    assert client.get(f"/media/{mid}/file?token={access_token}").status_code == 401

    # Scoped media token is rejected on API endpoints
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {media_token}"}).status_code == 401

    # Scoped media token succeeds on media download
    assert client.get(f"/media/{mid}/file?token={media_token}").status_code == 200

    # Refresh token mints fresh access/refresh/media tokens
    ref = client.post("/auth/refresh", json={"refresh_token": refresh_token})
    assert ref.status_code == 200
    assert "access_token" in ref.json()
    assert "media_token" in ref.json()

    # Dedicated /auth/media-token endpoint works
    mt = client.get("/auth/media-token", headers=hdr)
    assert mt.status_code == 200
    assert mt.json()["media_token"]


def test_email_validation_and_csp_headers(client):
    bad_email = client.post(
        "/auth/register",
        json={"email": "not-an-email", "name": "Bad", "password": "strongpassword123"},
    )
    assert bad_email.status_code == 422

    res = client.get("/health")
    assert res.status_code == 200
    assert "content-security-policy" in res.headers
    assert res.headers.get("x-content-type-options") == "nosniff"


def test_rate_limiter_enforces_limit_and_caps_keys(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    limiter = InMemoryRateLimiter(max_requests=2, window_seconds=60, max_keys=2)
    limiter.check("ip1")
    limiter.check("ip1")
    with pytest.raises(HTTPException) as exc:
        limiter.check("ip1")
    assert exc.value.status_code == 429

    # Adding more distinct keys respects max_keys bound cleanly
    limiter.check("ip2")
    limiter.check("ip3")
    assert len(limiter.requests) <= 2
