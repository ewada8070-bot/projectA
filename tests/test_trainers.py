import pytest


def test_create_trainer(client, admin_headers):
    res = client.post("/trainers", json={"name": "김코치", "specialty": "WEIGHT"}, headers=admin_headers)
    assert res.status_code == 201
    assert res.json() == {"id": 1, "name": "김코치", "specialty": "WEIGHT"}


def test_create_trainer_without_token(client):
    res = client.post("/trainers", json={"name": "김코치", "specialty": "WEIGHT"})
    assert res.status_code == 401
    assert res.json()["code"] == "UNAUTHORIZED"


def test_create_trainer_wrong_token(client):
    res = client.post(
        "/trainers", json={"name": "김코치", "specialty": "WEIGHT"}, headers={"X-Admin-Token": "wrong"}
    )
    assert res.status_code == 403
    assert res.json()["code"] == "FORBIDDEN"


@pytest.mark.parametrize(
    "body",
    [
        {"name": "", "specialty": "WEIGHT"},
        {"name": "가" * 21, "specialty": "WEIGHT"},
        {"name": 123, "specialty": "WEIGHT"},
        {"name": "김코치", "specialty": "BOXING"},
        {"name": "김코치"},
    ],
)
def test_create_trainer_invalid_input(client, admin_headers, body):
    res = client.post("/trainers", json=body, headers=admin_headers)
    assert res.status_code == 422
    assert res.json()["code"] == "INVALID_INPUT"
    assert "message" in res.json()


def test_list_trainers_with_filter(client, admin_headers):
    client.post("/trainers", json={"name": "김코치", "specialty": "WEIGHT"}, headers=admin_headers)
    client.post("/trainers", json={"name": "이코치", "specialty": "YOGA"}, headers=admin_headers)

    assert len(client.get("/trainers").json()) == 2
    yoga = client.get("/trainers", params={"specialty": "YOGA"}).json()
    assert [t["name"] for t in yoga] == ["이코치"]


def test_list_trainers_invalid_specialty(client):
    res = client.get("/trainers", params={"specialty": "BOXING"})
    assert res.status_code == 422
    assert res.json()["code"] == "INVALID_INPUT"


def test_get_trainer(client, trainer):
    res = client.get(f"/trainers/{trainer['id']}")
    assert res.status_code == 200
    assert res.json() == trainer


def test_get_trainer_not_found(client):
    res = client.get("/trainers/999")
    assert res.status_code == 404
    assert res.json()["code"] == "TRAINER_NOT_FOUND"
