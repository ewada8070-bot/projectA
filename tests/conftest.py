import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.store import store

# 테스트 전용 토큰. 실제 토큰은 환경 변수(.env)에만 둔다.
TEST_TOKEN = "test-admin-token"


@pytest.fixture(autouse=True)
def _env_and_store(monkeypatch):
    monkeypatch.setenv("ADMIN_TOKEN", TEST_TOKEN)
    store.reset()
    yield
    store.reset()


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def admin_headers():
    return {"X-Admin-Token": TEST_TOKEN}


@pytest.fixture
def trainer(client, admin_headers):
    res = client.post("/trainers", json={"name": "김코치", "specialty": "WEIGHT"}, headers=admin_headers)
    assert res.status_code == 201
    return res.json()


@pytest.fixture
def book(client):
    def _book(trainer_id, member_name="민수", date="2026-12-10", hour=18):
        return client.post(
            "/bookings",
            json={"trainer_id": trainer_id, "member_name": member_name, "date": date, "hour": hour},
        )

    return _book
