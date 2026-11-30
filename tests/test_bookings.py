import logging

import pytest


def assert_error(res, status, code):
    assert res.status_code == status
    body = res.json()
    assert body["code"] == code
    assert "message" in body


def test_create_booking(trainer, book):
    res = book(trainer["id"])
    assert res.status_code == 201
    assert res.json() == {
        "id": 1,
        "trainer_id": trainer["id"],
        "member_name": "민수",
        "date": "2026-12-10",
        "hour": 18,
        "status": "BOOKED",
    }


# ---------- R1 운영 시간 ----------
@pytest.mark.parametrize("hour", [6, 21])
def test_r1_hour_boundary_ok(trainer, book, hour):
    assert book(trainer["id"], hour=hour).status_code == 201


@pytest.mark.parametrize("hour", [5, 22, -1, 18.5, "18", True, None])
def test_r1_hour_out_of_range(trainer, book, hour):
    assert_error(book(trainer["id"], hour=hour), 422, "INVALID_INPUT")


# ---------- R2 날짜 ----------
@pytest.mark.parametrize("date", ["2026-02-30", "2026-13-01", "2026/12/10", "20261210", "2026-1-5", "", 20261210])
def test_r2_invalid_date(trainer, book, date):
    assert_error(book(trainer["id"], date=date), 422, "INVALID_INPUT")


def test_r2_leap_day_ok(trainer, book):
    assert book(trainer["id"], date="2028-02-29").status_code == 201


# ---------- R3 이름 ----------
@pytest.mark.parametrize("name", ["", "가" * 21, 123, None])
def test_r3_invalid_member_name(trainer, book, name):
    assert_error(book(trainer["id"], member_name=name), 422, "INVALID_INPUT")


def test_r3_name_20_chars_ok(trainer, book):
    assert book(trainer["id"], member_name="가" * 20).status_code == 201


# ---------- R4 없는 트레이너 ----------
def test_r4_trainer_not_found(book):
    assert_error(book(999), 404, "TRAINER_NOT_FOUND")


# ---------- R5 시간 중복 ----------
def test_r5_slot_taken(trainer, book):
    assert book(trainer["id"], member_name="민수").status_code == 201
    assert_error(book(trainer["id"], member_name="지영"), 409, "SLOT_TAKEN")


def test_r5_next_hour_is_ok(trainer, book):
    assert book(trainer["id"], member_name="민수", hour=18).status_code == 201
    assert book(trainer["id"], member_name="지영", hour=19).status_code == 201


def test_r5_other_trainer_same_time_ok(client, admin_headers, trainer, book):
    other = client.post("/trainers", json={"name": "박코치", "specialty": "YOGA"}, headers=admin_headers).json()
    assert book(trainer["id"], member_name="민수").status_code == 201
    assert book(other["id"], member_name="지영").status_code == 201


# ---------- R6 하루 한도 ----------
def test_r6_daily_limit(trainer, book):
    assert book(trainer["id"], hour=10).status_code == 201
    assert book(trainer["id"], hour=11).status_code == 201  # 2번째는 성공
    assert_error(book(trainer["id"], hour=12), 409, "DAILY_LIMIT")  # 3번째는 409


def test_r6_other_day_ok(trainer, book):
    assert book(trainer["id"], hour=10).status_code == 201
    assert book(trainer["id"], hour=11).status_code == 201
    assert book(trainer["id"], hour=10, date="2026-12-11").status_code == 201


def test_r6_canceled_not_counted(client, trainer, book):
    first = book(trainer["id"], hour=10).json()
    assert book(trainer["id"], hour=11).status_code == 201
    assert client.delete(f"/bookings/{first['id']}").status_code == 204
    assert book(trainer["id"], hour=12).status_code == 201


# ---------- 조회 ----------
def test_list_bookings_filters_and_includes_canceled(client, admin_headers, trainer, book):
    other = client.post("/trainers", json={"name": "박코치", "specialty": "YOGA"}, headers=admin_headers).json()
    b1 = book(trainer["id"], member_name="민수", hour=10).json()
    book(trainer["id"], member_name="지영", hour=11, date="2026-12-11")
    book(other["id"], member_name="철수", hour=10)
    client.delete(f"/bookings/{b1['id']}")

    assert len(client.get("/bookings").json()) == 3
    res = client.get("/bookings", params={"trainer_id": trainer["id"], "date": "2026-12-10"}).json()
    assert [(b["id"], b["status"]) for b in res] == [(b1["id"], "CANCELED")]


def test_list_bookings_invalid_date(client):
    assert_error(client.get("/bookings", params={"date": "2026-02-30"}), 422, "INVALID_INPUT")


def test_get_booking(client, trainer, book):
    created = book(trainer["id"]).json()
    res = client.get(f"/bookings/{created['id']}")
    assert res.status_code == 200
    assert res.json() == created


def test_get_booking_not_found(client):
    assert_error(client.get("/bookings/999"), 404, "BOOKING_NOT_FOUND")


# ---------- 취소 ----------
def test_cancel_booking(client, trainer, book):
    created = book(trainer["id"]).json()
    res = client.delete(f"/bookings/{created['id']}")
    assert res.status_code == 204
    assert res.content == b""
    assert client.get(f"/bookings/{created['id']}").json()["status"] == "CANCELED"


def test_cancel_not_found(client):
    assert_error(client.delete("/bookings/999"), 404, "BOOKING_NOT_FOUND")


def test_cancel_twice(client, trainer, book):
    created = book(trainer["id"]).json()
    client.delete(f"/bookings/{created['id']}")
    assert_error(client.delete(f"/bookings/{created['id']}"), 409, "ALREADY_CANCELED")


def test_rebook_after_cancel(client, trainer, book):
    created = book(trainer["id"], member_name="민수").json()
    client.delete(f"/bookings/{created['id']}")
    res = book(trainer["id"], member_name="지영")
    assert res.status_code == 201
    assert res.json()["status"] == "BOOKED"


# ---------- 로그 ----------
def test_logs_have_ids_but_no_name_or_token(client, admin_headers, trainer, book, caplog):
    caplog.set_level(logging.INFO)
    created = book(trainer["id"], member_name="비밀회원").json()
    client.delete(f"/bookings/{created['id']}")

    text = caplog.text
    assert f"booking_id={created['id']}" in text
    assert f"trainer_id={trainer['id']}" in text
    assert "비밀회원" not in text
    assert admin_headers["X-Admin-Token"] not in text


# ---------- 공통 에러 형식 ----------
def test_malformed_json_is_invalid_input(client):
    res = client.post("/bookings", content="{not json", headers={"Content-Type": "application/json"})
    assert_error(res, 422, "INVALID_INPUT")
