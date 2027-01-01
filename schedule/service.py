from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder

from common import commit_or_409, get_or_404
from goal.model import Goal
from schedule import repository
from schedule.model import Schedule
from schedule.unmet import find_unmet
from timetable.query import check_date_range

def to_response(db, schedule):
    return {
        'schedule_id': schedule.schedule_id,
        'goal_id': schedule.goal_id,
        'title': schedule.title,
        'start_at': schedule.start_at,
        'end_at': schedule.end_at,
        'is_completed': schedule.is_completed,
        # 달력의 경고 표시에 쓴다. 저장하지 않고 현재 시간표로 계산하며, 완료한 일정에는 경고하지 않는다.
        'unmet': [] if schedule.is_completed else find_unmet(
            db, schedule.goal_id, schedule.start_at, schedule.end_at
        )
    }

def get_schedules(db, start_date, end_date):
    check_date_range(start_date, end_date)
    return [to_response(db, schedule) for schedule in repository.find_between(db, start_date, end_date)]

def save_schedule(db, request, schedule_id=None):
    schedule = Schedule() if schedule_id is None else get_or_404(db, Schedule, schedule_id, '일정')
    if request.goal_id is not None:
        get_or_404(db, Goal, request.goal_id, '목표')

    # 제목이나 완료 여부만 바꿀 때는 이미 확인한 조건을 다시 묻지 않는다.
    moved = (schedule.goal_id, schedule.start_at, schedule.end_at) != (
        request.goal_id, request.start_at, request.end_at
    )
    if moved and not request.allow_unmet:
        unmet = find_unmet(db, request.goal_id, request.start_at, request.end_at)
        if unmet:
            raise HTTPException(409, jsonable_encoder({
                'code': 'CONDITION_UNMET', 'message': '필요한 조건을 만족하지 않는 시간이 있습니다.', 'unmet': unmet
            }))

    for field, value in request.model_dump(exclude={'allow_unmet'}).items():
        setattr(schedule, field, value)
    db.add(schedule)
    commit_or_409(db, '일정을 저장하지 못했습니다.')
    return to_response(db, schedule)

def delete_schedule(db, schedule_id):
    db.delete(get_or_404(db, Schedule, schedule_id, '일정'))
    db.commit()
