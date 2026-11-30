"""메모리 저장소. DB나 파일을 쓰지 않는다."""
import threading

from app.errors import AppError


class Store:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.reset()

    def reset(self) -> None:
        self.trainers: dict[int, dict] = {}
        self.bookings: dict[int, dict] = {}
        self._next_trainer_id = 1
        self._next_booking_id = 1

    # ---------- 트레이너 ----------
    def add_trainer(self, name: str, specialty: str) -> dict:
        with self._lock:
            trainer = {"id": self._next_trainer_id, "name": name, "specialty": specialty}
            self.trainers[trainer["id"]] = trainer
            self._next_trainer_id += 1
            return dict(trainer)

    def list_trainers(self, specialty: str | None = None) -> list[dict]:
        return [dict(t) for t in self.trainers.values() if specialty is None or t["specialty"] == specialty]

    def get_trainer(self, trainer_id: int) -> dict:
        trainer = self.trainers.get(trainer_id)
        if trainer is None:
            raise AppError(404, "TRAINER_NOT_FOUND", f"trainer {trainer_id} not found")
        return dict(trainer)

    # ---------- 예약 ----------
    def add_booking(self, trainer_id: int, member_name: str, date: str, hour: int) -> dict:
        # 검사와 저장을 한 번에 잠가서 동시 요청에도 R5/R6이 깨지지 않게 한다.
        with self._lock:
            if trainer_id not in self.trainers:  # R4
                raise AppError(404, "TRAINER_NOT_FOUND", f"trainer {trainer_id} not found")

            active = [b for b in self.bookings.values() if b["status"] == "BOOKED" and b["date"] == date]

            if any(b["trainer_id"] == trainer_id and b["hour"] == hour for b in active):  # R5
                raise AppError(409, "SLOT_TAKEN", "this trainer is already booked at that time")

            if sum(1 for b in active if b["member_name"] == member_name) >= 2:  # R6
                raise AppError(409, "DAILY_LIMIT", "a member can have at most 2 bookings per day")

            booking = {
                "id": self._next_booking_id,
                "trainer_id": trainer_id,
                "member_name": member_name,
                "date": date,
                "hour": hour,
                "status": "BOOKED",
            }
            self.bookings[booking["id"]] = booking
            self._next_booking_id += 1
            return dict(booking)

    def list_bookings(self, trainer_id: int | None = None, date: str | None = None) -> list[dict]:
        return [
            dict(b)
            for b in self.bookings.values()
            if (trainer_id is None or b["trainer_id"] == trainer_id) and (date is None or b["date"] == date)
        ]

    def get_booking(self, booking_id: int) -> dict:
        booking = self.bookings.get(booking_id)
        if booking is None:
            raise AppError(404, "BOOKING_NOT_FOUND", f"booking {booking_id} not found")
        return dict(booking)

    def cancel_booking(self, booking_id: int) -> dict:
        with self._lock:
            booking = self.bookings.get(booking_id)
            if booking is None:
                raise AppError(404, "BOOKING_NOT_FOUND", f"booking {booking_id} not found")
            if booking["status"] == "CANCELED":
                raise AppError(409, "ALREADY_CANCELED", "booking is already canceled")
            booking["status"] = "CANCELED"
            return dict(booking)


store = Store()
