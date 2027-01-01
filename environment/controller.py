from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from db_connect import get_db
from environment import service
from environment.schema import EnvironmentRequest, EnvironmentResponse
from schedule.impact import ScheduleAction

router = APIRouter(prefix="/environments", tags=["Environments"])

@router.get("", response_model=list[EnvironmentResponse])
def get_environments(db: Session = Depends(get_db)):
    return service.get_environments(db)

@router.post("", response_model=EnvironmentResponse, status_code=201)
def create_environment(request: EnvironmentRequest, db: Session = Depends(get_db)):
    return service.create_environment(db, request)

@router.put("/{environment_id}", response_model=EnvironmentResponse)
def update_environment(
    environment_id: int, request: EnvironmentRequest,
    schedule_action: ScheduleAction | None = None, db: Session = Depends(get_db)
):
    return service.update_environment(db, environment_id, request, schedule_action)

@router.delete("/{environment_id}", status_code=204)
def delete_environment(environment_id: int, db: Session = Depends(get_db)):
    service.delete_environment(db, environment_id)
