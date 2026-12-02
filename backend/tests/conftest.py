"""
pytest configuration and fixtures for EchoLegacy backend tests.
"""
import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Use in-memory SQLite for tests
os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = "sqlite:///./test_echolegacy.db"
os.environ["LLM_PROVIDER"] = "mock"
os.environ["WHISPER_MODEL_SIZE"] = "tiny"
os.environ["JWT_SECRET_KEY"] = "test-jwt-secret-key-for-testing"
os.environ["APP_SECRET_KEY"] = "test-app-secret-key-for-testing"
os.environ["AUDIO_STORAGE_PATH"] = "./test_storage/audio"

from app.database import Base, get_db
from app.main import app as fastapi_app
import app.models  # noqa: register models

TEST_DB_URL = "sqlite:///./test_echolegacy.db"
engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="session", autouse=True)
def setup_db():
    engine.dispose()
    for f in ["./test_echolegacy.db", "./test_echolegacy.db-wal", "./test_echolegacy.db-shm"]:
        if os.path.exists(f):
            try:
                os.remove(f)
            except Exception:
                pass
    Base.metadata.create_all(bind=engine)
    from app.database import create_fts_tables
    create_fts_tables(TEST_DB_URL)
    os.makedirs("./test_storage/audio", exist_ok=True)
    yield
    engine.dispose()
    for f in ["./test_echolegacy.db", "./test_echolegacy.db-wal", "./test_echolegacy.db-shm"]:
        if os.path.exists(f):
            try:
                os.remove(f)
            except Exception:
                pass


@pytest.fixture
def db():
    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)
    yield session
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def client(db):
    def override_get_db():
        try:
            yield db
        finally:
            pass

    fastapi_app.dependency_overrides[get_db] = override_get_db
    with TestClient(fastapi_app) as c:
        yield c
    fastapi_app.dependency_overrides.clear()


@pytest.fixture
def storyteller_token(client):
    client.post("/auth/register", json={
        "email": "storyteller@test.com",
        "name": "Test Storyteller",
        "password": "password123",
        "role": "storyteller",
    })
    resp = client.post("/auth/login", json={
        "email": "storyteller@test.com",
        "password": "password123",
    })
    return resp.json()["access_token"]


@pytest.fixture
def family_token(client):
    client.post("/auth/register", json={
        "email": "family@test.com",
        "name": "Test Family Member",
        "password": "password123",
        "role": "family_member",
    })
    resp = client.post("/auth/login", json={
        "email": "family@test.com",
        "password": "password123",
    })
    return resp.json()["access_token"]


@pytest.fixture
def admin_token(client, db):
    from app.services import auth_service
    from app.models.user import UserRole
    admin = auth_service.get_user_by_email(db, "admin@test.com")
    if not admin:
        auth_service.create_user(db, "admin@test.com", "Test Admin", "password123", UserRole.admin)
    resp = client.post("/auth/login", json={
        "email": "admin@test.com",
        "password": "password123",
    })
    return resp.json()["access_token"]
