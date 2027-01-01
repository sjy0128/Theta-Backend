from fastapi import HTTPException

from common import get_or_404
from environment.model import Environment
from goal.model import Goal
from schedule.impact import apply_environment_change
from timetable import repository
from timetable.calculator import find_available_ranges
from timetable.model import TimetableException, WeeklyTimetable
from timetable.query import check_date_range, get_blocks_by_date, get_conditions_by_environment
from timetable.schema import format_clock

SAVE_FAILED = '시간표를 저장하지 못했습니다.'

def check_overlap(overlapping):
    if overlapping:
        start, end = format_clock(overlapping.start_minute), format_clock(overlapping.end_minute)
        raise HTTPException(409, f'이미 등록한 {start}~{end} 구간과 겹칩니다.')

def save_weekly(db, request, schedule_action, weekly_timetable_id=None):
    if weekly_timetable_id is None:
        weekly = WeeklyTimetable()
    else:
        weekly = get_or_404(db, WeeklyTimetable, weekly_timetable_id, '반복 시간표')
    get_or_404(db, Environment, request.environment_id, '환경')
    check_overlap(repository.find_overlapping_weekly(
        db, request.weekday, request.start_time, request.end_time, weekly_timetable_id
    ))

    with apply_environment_change(db, schedule_action, SAVE_FAILED):
        weekly.weekday = request.weekday
        weekly.start_minute = request.start_time
        weekly.end_minute = request.end_time
        weekly.environment_id = request.environment_id
        db.add(weekly)
    return weekly

def delete_weekly(db, weekly_timetable_id, schedule_action):
    weekly = get_or_404(db, WeeklyTimetable, weekly_timetable_id, '반복 시간표')
    with apply_environment_change(db, schedule_action, SAVE_FAILED):
        db.delete(weekly)

def get_exceptions(db, start_date, end_date):
    check_date_range(start_date, end_date)
    return repository.find_exceptions(db, start_date, end_date)

def save_exception(db, request, schedule_action, timetable_exception_id=None):
    if timetable_exception_id is None:
        exception = TimetableException()
    else:
        exception = get_or_404(db, TimetableException, timetable_exception_id, '예외 시간표')
    get_or_404(db, Environment, request.environment_id, '환경')
    check_overlap(repository.find_overlapping_exception(
        db, request.exception_date, request.start_time, request.end_time, timetable_exception_id
    ))

    with apply_environment_change(db, schedule_action, SAVE_FAILED):
        exception.exception_date = request.exception_date
        exception.start_minute = request.start_time
        exception.end_minute = request.end_time
        exception.environment_id = request.environment_id
        db.add(exception)
    return exception

def delete_exception(db, timetable_exception_id, schedule_action):
    exception = get_or_404(db, TimetableException, timetable_exception_id, '예외 시간표')
    with apply_environment_change(db, schedule_action, SAVE_FAILED):
        db.delete(exception)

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
