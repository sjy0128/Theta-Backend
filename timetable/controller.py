from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from db_connect import get_db
from schedule.impact import ScheduleAction
from timetable import repository, service
from timetable.schema import (
    AvailableTimeResponse, TimetableBlockResponse, TimetableExceptionRequest,
    TimetableExceptionResponse, WeeklyTimetableCreateRequest, WeeklyTimetableRequest, WeeklyTimetableResponse
)

router = APIRouter(prefix="/timetable", tags=["Timetable"])

@router.get("", response_model=list[TimetableBlockResponse])
def get_timetable(start_date: date, end_date: date, db: Session = Depends(get_db)):
    return service.get_timetable(db, start_date, end_date)

@router.get("/available-times", response_model=list[AvailableTimeResponse])
def get_available_times(goal_id: int, start_date: date, end_date: date, db: Session = Depends(get_db)):
    return service.get_available_times(db, goal_id, start_date, end_date)

@router.get("/weekly", response_model=list[WeeklyTimetableResponse])
def get_weekly(db: Session = Depends(get_db)):
    return repository.find_weekly(db)

@router.post("/weekly", response_model=list[WeeklyTimetableResponse], status_code=201)
def create_weekly(
    request: WeeklyTimetableCreateRequest, schedule_action: ScheduleAction | None = None,
    db: Session = Depends(get_db)
):
    return service.create_weekly(db, request, schedule_action)

@router.put("/weekly/{weekly_timetable_id}", response_model=WeeklyTimetableResponse)
def update_weekly(
    weekly_timetable_id: int, request: WeeklyTimetableRequest,
    schedule_action: ScheduleAction | None = None, db: Session = Depends(get_db)
):
    return service.update_weekly(db, weekly_timetable_id, request, schedule_action)

@router.delete("/weekly/{weekly_timetable_id}", status_code=204)
def delete_weekly(
    weekly_timetable_id: int, schedule_action: ScheduleAction | None = None, db: Session = Depends(get_db)
):
    service.delete_weekly(db, weekly_timetable_id, schedule_action)

@router.get("/exceptions", response_model=list[TimetableExceptionResponse])
def get_exceptions(start_date: date, end_date: date, db: Session = Depends(get_db)):
    return service.get_exceptions(db, start_date, end_date)

@router.post("/exceptions", response_model=TimetableExceptionResponse, status_code=201)
def create_exception(
    request: TimetableExceptionRequest, schedule_action: ScheduleAction | None = None, db: Session = Depends(get_db)
):
    return service.save_exception(db, request, schedule_action)

@router.put("/exceptions/{timetable_exception_id}", response_model=TimetableExceptionResponse)
def update_exception(
    timetable_exception_id: int, request: TimetableExceptionRequest,
    schedule_action: ScheduleAction | None = None, db: Session = Depends(get_db)
):
    return service.save_exception(db, request, schedule_action, timetable_exception_id)

@router.delete("/exceptions/{timetable_exception_id}", status_code=204)
def delete_exception(
    timetable_exception_id: int, schedule_action: ScheduleAction | None = None, db: Session = Depends(get_db)
):
    service.delete_exception(db, timetable_exception_id, schedule_action)
