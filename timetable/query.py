from collections import defaultdict
from datetime import timedelta

from fastapi import HTTPException

from timetable import repository
from timetable.calculator import Block, apply_exceptions

MAX_DAYS = 62

def check_date_range(start_date, end_date):
    if not 0 <= (end_date - start_date).days < MAX_DAYS:
        raise HTTPException(422, f'조회 기간은 1일 이상 {MAX_DAYS}일 이하여야 합니다.')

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
