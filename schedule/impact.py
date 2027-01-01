from contextlib import contextmanager
from datetime import datetime, timedelta
from typing import Literal

from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder
from sqlalchemy.exc import IntegrityError

from goal.model import Goal
from schedule import repository
from schedule.unmet import find_unmet

# keep: 경고를 남기고 일정 유지, delete: 걸리는 일정 모두 삭제
ScheduleAction = Literal['keep', 'delete']

def now():
    return datetime.now()

def get_minutes(unmet):
    return {
        row['start_at'] + timedelta(minutes=i)
        for row in unmet for i in range((row['end_at'] - row['start_at']) // timedelta(minutes=1))
    }

@contextmanager
def apply_environment_change(db, action, conflict_message):
    """시간표나 환경의 변경을 저장한다.

    변경 때문에 새로 조건이 부족해지는 일정이 있는데 처리 방법(action)이 없으면,
    변경을 되돌리고 해당 일정 목록을 409로 알린다. 이미 지났거나 완료한 일정은 제외한다.
    """
    schedules = repository.find_remaining(db, now())
    before = {s.schedule_id: get_minutes(find_unmet(db, s.goal_id, s.start_at, s.end_at)) for s in schedules}

    try:
        yield
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, conflict_message)

    affected = []
    for schedule in schedules:
        unmet = find_unmet(db, schedule.goal_id, schedule.start_at, schedule.end_at)
        if get_minutes(unmet) - before[schedule.schedule_id]:
            affected.append((schedule, unmet))

    if affected and action is None:
        detail = jsonable_encoder({
            'code': 'SCHEDULES_AFFECTED',
            'message': '변경하면 조건이 부족해지는 일정이 있습니다.',
            'schedules': [{
                'schedule_id': schedule.schedule_id,
                'title': schedule.title or db.get(Goal, schedule.goal_id).title,
                'start_at': schedule.start_at,
                'end_at': schedule.end_at,
                'unmet': unmet
            } for schedule, unmet in affected]
        })
        db.rollback()
        raise HTTPException(409, detail)

    if action == 'delete':
        for schedule, _ in affected:
            db.delete(schedule)
    db.commit()
