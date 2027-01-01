from collections import defaultdict
from datetime import timedelta

from fastapi import HTTPException

from common import commit_or_409, get_or_404
from environment.model import Environment
from goal.model import Goal
from timetable import repository
from timetable.calculator import Block, apply_exceptions, find_available_ranges
from timetable.model import TimetableException, WeeklyTimetable
from timetable.schema import format_clock

MAX_DAYS = 62
SAVE_FAILED = '시간표를 저장하지 못했습니다.'

def check_overlap(overlapping):
    if overlapping:
        start, end = format_clock(overlapping.start_minute), format_clock(overlapping.end_minute)
        raise HTTPException(409, f'이미 등록한 {start}~{end} 구간과 겹칩니다.')

def check_date_range(start_date, end_date):
    if not 0 <= (end_date - start_date).days < MAX_DAYS:
        raise HTTPException(422, f'조회 기간은 1일 이상 {MAX_DAYS}일 이하여야 합니다.')

def save_weekly(db, request, weekly_timetable_id=None):
    if weekly_timetable_id is None:
        weekly = WeeklyTimetable()
    else:
        weekly = get_or_404(db, WeeklyTimetable, weekly_timetable_id, '반복 시간표')
    get_or_404(db, Environment, request.environment_id, '환경')
    check_overlap(repository.find_overlapping_weekly(
        db, request.weekday, request.start_time, request.end_time, weekly_timetable_id
    ))

    weekly.weekday = request.weekday
    weekly.start_minute = request.start_time
    weekly.end_minute = request.end_time
    weekly.environment_id = request.environment_id
    db.add(weekly)
    commit_or_409(db, SAVE_FAILED)
    return weekly

def delete_weekly(db, weekly_timetable_id):
    db.delete(get_or_404(db, WeeklyTimetable, weekly_timetable_id, '반복 시간표'))
    db.commit()

def get_exceptions(db, start_date, end_date):
    check_date_range(start_date, end_date)
    return repository.find_exceptions(db, start_date, end_date)

def save_exception(db, request, timetable_exception_id=None):
    if timetable_exception_id is None:
        exception = TimetableException()
    else:
        exception = get_or_404(db, TimetableException, timetable_exception_id, '예외 시간표')
    get_or_404(db, Environment, request.environment_id, '환경')
    check_overlap(repository.find_overlapping_exception(
        db, request.exception_date, request.start_time, request.end_time, timetable_exception_id
    ))

    exception.exception_date = request.exception_date
    exception.start_minute = request.start_time
    exception.end_minute = request.end_time
    exception.environment_id = request.environment_id
    db.add(exception)
    commit_or_409(db, SAVE_FAILED)
    return exception

def delete_exception(db, timetable_exception_id):
    db.delete(get_or_404(db, TimetableException, timetable_exception_id, '예외 시간표'))
    db.commit()

def get_blocks_by_date(db, start_date, end_date):
    """날짜마다 반복 시간표에 예외를 적용한 결과를 만든다."""
    weekly, exceptions = defaultdict(list), defaultdict(list)
    for row in repository.find_weekly(db):
        weekly[row.weekday].append(Block(row.start_minute, row.end_minute, row.environment_id))
    for row in repository.find_exceptions(db, start_date, end_date):
        exceptions[row.exception_date].append(Block(row.start_minute, row.end_minute, row.environment_id, True))

    dates = [start_date + timedelta(days=i) for i in range((end_date - start_date).days + 1)]
    return {day: apply_exceptions(weekly[day.weekday()], exceptions[day]) for day in dates}

def get_conditions_by_environment(db):
    return defaultdict(set, repository.find_conditions_by_environment(db))

def get_timetable(db, start_date, end_date):
    check_date_range(start_date, end_date)
    return [
        {'date': day, **block._asdict()}
        for day, blocks in get_blocks_by_date(db, start_date, end_date).items() for block in blocks
    ]

def get_available_times(db, goal_id, start_date, end_date):
    check_date_range(start_date, end_date)
    expression = get_or_404(db, Goal, goal_id, '목표').required_condition
    conditions = get_conditions_by_environment(db)
    return [
        {'date': day, 'start_minute': start, 'end_minute': end}
        for day, blocks in get_blocks_by_date(db, start_date, end_date).items()
        for start, end in find_available_ranges(blocks, expression, conditions)
    ]
