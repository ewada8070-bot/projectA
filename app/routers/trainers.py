from fastapi import APIRouter, Depends, status

from app.deps import require_admin
from app.schemas import ErrorResponse, Specialty, Trainer, TrainerCreate
from app.store import store

router = APIRouter(prefix="/trainers", tags=["trainers"])


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=Trainer,
    dependencies=[Depends(require_admin)],
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
def create_trainer(body: TrainerCreate):
    """트레이너 등록 (관리자만, X-Admin-Token 헤더 필요)"""
    return store.add_trainer(body.name, body.specialty)


@router.get("", response_model=list[Trainer], responses={422: {"model": ErrorResponse}})
def list_trainers(specialty: Specialty | None = None):
    """트레이너 목록 (specialty로 필터 가능)"""
    return store.list_trainers(specialty)


@router.get("/{trainer_id}", response_model=Trainer, responses={404: {"model": ErrorResponse}})
def get_trainer(trainer_id: int):
    """트레이너 한 명 조회"""
    return store.get_trainer(trainer_id)
