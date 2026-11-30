import logging

from fastapi import APIRouter, Query, Response, status

from app.errors import AppError
from app.schemas import DATE_PATTERN, Booking, BookingCreate, ErrorResponse, validate_real_date
from app.store import store

# 토큰과 member_name은 로그에 남기지 않는다. (예약 id, 트레이너 id만)
logger = logging.getLogger("app.bookings")

router = APIRouter(prefix="/bookings", tags=["bookings"])


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=Booking,
    responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
def create_booking(body: BookingCreate):
    """PT 예약"""
    booking = store.add_booking(body.trainer_id, body.member_name, body.date, body.hour)
    logger.info("booking created: booking_id=%s trainer_id=%s", booking["id"], booking["trainer_id"])
    return booking


@router.get("", response_model=list[Booking], responses={422: {"model": ErrorResponse}})
def list_bookings(
    trainer_id: int | None = None,
    date: str | None = Query(default=None, pattern=DATE_PATTERN, examples=["2026-12-10"]),
):
    """예약 목록 (trainer_id, date 모두 선택 / 취소된 예약 포함)"""
    if date is not None:
        try:
            validate_real_date(date)
        except ValueError as e:
            raise AppError(422, "INVALID_INPUT", f"date: {e}")
    return store.list_bookings(trainer_id, date)


@router.get("/{booking_id}", response_model=Booking, responses={404: {"model": ErrorResponse}})
def get_booking(booking_id: int):
    """예약 한 개 조회"""
    return store.get_booking(booking_id)


@router.delete(
    "/{booking_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
def cancel_booking(booking_id: int):
    """예약 취소 (삭제하지 않고 status를 CANCELED로 변경)"""
    booking = store.cancel_booking(booking_id)
    logger.info("booking canceled: booking_id=%s trainer_id=%s", booking["id"], booking["trainer_id"])
    return Response(status_code=status.HTTP_204_NO_CONTENT)
