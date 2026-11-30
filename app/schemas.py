from datetime import date as date_type
from typing import Literal

from pydantic import BaseModel, Field, StrictInt, StrictStr, field_validator

Specialty = Literal["WEIGHT", "PILATES", "YOGA"]
BookingStatus = Literal["BOOKED", "CANCELED"]

DATE_PATTERN = r"^\d{4}-\d{2}-\d{2}$"


def validate_real_date(value: str) -> str:
    """R2: YYYY-MM-DD 형식이면서 실제로 존재하는 날짜인지 확인한다."""
    try:
        date_type.fromisoformat(value)
    except ValueError:
        raise ValueError("date must be a real date in YYYY-MM-DD format")
    return value


# ---------- 트레이너 ----------
class TrainerCreate(BaseModel):
    name: StrictStr = Field(min_length=1, max_length=20, examples=["김코치"])
    specialty: Specialty


class Trainer(BaseModel):
    id: int
    name: str
    specialty: Specialty


# ---------- 예약 ----------
class BookingCreate(BaseModel):
    trainer_id: StrictInt = Field(examples=[1])
    member_name: StrictStr = Field(min_length=1, max_length=20, examples=["민수"])  # R3
    date: StrictStr = Field(pattern=DATE_PATTERN, examples=["2026-12-10"])  # R2
    hour: StrictInt = Field(ge=6, le=21, examples=[18])  # R1

    @field_validator("date")
    @classmethod
    def _check_date(cls, v: str) -> str:
        return validate_real_date(v)


class Booking(BaseModel):
    id: int
    trainer_id: int
    member_name: str
    date: str
    hour: int
    status: BookingStatus


class ErrorResponse(BaseModel):
    code: str
    message: str
