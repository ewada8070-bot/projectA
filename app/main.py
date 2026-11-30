import logging

from fastapi import FastAPI

from app.config import get_admin_token
from app.errors import register_error_handlers
from app.routers import bookings, trainers

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

if get_admin_token() is None:
    logging.getLogger("app").warning("ADMIN_TOKEN is not set; admin endpoints will reject every request")

app = FastAPI(title="헬스장 PT 수업 예약 API", version="1.0.0")

register_error_handlers(app)
app.include_router(trainers.router)
app.include_router(bookings.router)
