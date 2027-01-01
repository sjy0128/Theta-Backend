from sqlalchemy import select

from environment.model import EnvironmentCondition
from timetable.model import TimetableException, WeeklyTimetable

def find_weekly(db):
    return db.scalars(select(WeeklyTimetable).order_by(WeeklyTimetable.weekday, WeeklyTimetable.start_minute)).all()

def find_exceptions(db, start_date, end_date):
    return db.scalars(
        select(TimetableException)
        .where(TimetableException.exception_date.between(start_date, end_date))
        .order_by(TimetableException.exception_date, TimetableException.start_minute)
    ).all()

def find_overlapping_weekly(db, weekday, start_minute, end_minute, excluded_id):
    return db.scalar(select(WeeklyTimetable).where(
        WeeklyTimetable.weekday == weekday,
        WeeklyTimetable.start_minute < end_minute,
        WeeklyTimetable.end_minute > start_minute,
        WeeklyTimetable.weekly_timetable_id != (excluded_id or 0)
    ).limit(1))

def find_overlapping_exception(db, exception_date, start_minute, end_minute, excluded_id):
    return db.scalar(select(TimetableException).where(
        TimetableException.exception_date == exception_date,
        TimetableException.start_minute < end_minute,
        TimetableException.end_minute > start_minute,
        TimetableException.timetable_exception_id != (excluded_id or 0)
    ).limit(1))

def find_conditions_by_environment(db):
    conditions = {}
    for environment_id, condition_id in db.execute(
        select(EnvironmentCondition.environment_id, EnvironmentCondition.condition_id)
    ):
        conditions.setdefault(environment_id, set()).add(condition_id)
    return conditions
