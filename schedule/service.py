from datetime import datetime, time, timedelta

from fastapi import HTTPException

from common import commit_or_409, get_or_404
from condition.model import Condition
from condition.service import get_condition_ids
from environment.model import Environment
from goal.model import Goal
from schedule import repository
from schedule.model import Schedule
from timetable.calculator import DAY_MINUTES, find_unmet_ranges
from timetable.service import check_date_range, get_blocks_by_date, get_conditions_by_environment

def find_unmet(db, goal, start_at, end_at):
    """일정에서 목표의 조건을 만족하지 않는 시간대와 부족한 조건을 찾는다."""
    conditions = get_conditions_by_environment(db)
    required = get_condition_ids(goal.required_condition)
    unmet = []

    for day, blocks in get_blocks_by_date(db, start_at.date(), end_at.date()).items():
        midnight = datetime.combine(day, time.min)
        start = max(0, (start_at - midnight) // timedelta(minutes=1))
        end = min(DAY_MINUTES, (end_at - midnight) // timedelta(minutes=1))

        for unmet_start, unmet_end, environment_id in find_unmet_ranges(
            blocks, goal.required_condition, conditions, start, end
        ):
            # 환경이 없으면 조건을 확인할 수 없으므로 environment와 missing_conditions를 비워 둔다.
            environment, missing = None, []
            if environment_id is not None:
                environment = db.get(Environment, environment_id).name
                missing = [db.get(Condition, i).name for i in sorted(required - conditions[environment_id])]
            unmet.append({
                'start_at': (midnight + timedelta(minutes=unmet_start)).isoformat(),
                'end_at': (midnight + timedelta(minutes=unmet_end)).isoformat(),
                'environment': environment,
                'missing_conditions': missing
            })
    return unmet

def get_schedules(db, start_date, end_date):
    check_date_range(start_date, end_date)
    return repository.find_between(db, start_date, end_date)

def save_schedule(db, request, schedule_id=None):
    schedule = Schedule() if schedule_id is None else get_or_404(db, Schedule, schedule_id, '일정')
    goal = None if request.goal_id is None else get_or_404(db, Goal, request.goal_id, '목표')

    # 제목이나 완료 여부만 바꿀 때는 이미 확인한 조건을 다시 묻지 않는다.
    moved = (schedule.goal_id, schedule.start_at, schedule.end_at) != (
        request.goal_id, request.start_at, request.end_at
    )
    if goal and moved and not request.allow_unmet:
        unmet = find_unmet(db, goal, request.start_at, request.end_at)
        if unmet:
            raise HTTPException(409, {
                'code': 'CONDITION_UNMET', 'message': '필요한 조건을 만족하지 않는 시간이 있습니다.', 'unmet': unmet
            })

    for field, value in request.model_dump(exclude={'allow_unmet'}).items():
        setattr(schedule, field, value)
    db.add(schedule)
    commit_or_409(db, '일정을 저장하지 못했습니다.')
    return schedule

def delete_schedule(db, schedule_id):
    db.delete(get_or_404(db, Schedule, schedule_id, '일정'))
    db.commit()
