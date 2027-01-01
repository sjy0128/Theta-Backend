from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from db_connect import get_db
from schedule import service
from schedule.schema import ScheduleRequest, ScheduleResponse

router = APIRouter(prefix="/schedules", tags=["Schedules"])

@router.get("", response_model=list[ScheduleResponse])
def get_schedules(start_date: date, end_date: date, db: Session = Depends(get_db)):
    return service.get_schedules(db, start_date, end_date)

@router.post("", response_model=ScheduleResponse, status_code=201)
def create_schedule(request: ScheduleRequest, db: Session = Depends(get_db)):
    return service.save_schedule(db, request)

@router.put("/{schedule_id}", response_model=ScheduleResponse)
def update_schedule(schedule_id: int, request: ScheduleRequest, db: Session = Depends(get_db)):
    return service.save_schedule(db, request, schedule_id)

@router.delete("/{schedule_id}", status_code=204)
def delete_schedule(schedule_id: int, db: Session = Depends(get_db)):
    service.delete_schedule(db, schedule_id)
