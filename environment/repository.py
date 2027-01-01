from sqlalchemy import exists, select
from sqlalchemy.orm import selectinload

from condition.model import Condition
from environment.model import Environment
from timetable.model import TimetableException, WeeklyTimetable

def find_all(db):
    return db.scalars(
        select(Environment).options(selectinload(Environment.conditions)).order_by(Environment.environment_id)
    ).all()

def find_conditions(db, condition_ids):
    return db.scalars(
        select(Condition).where(Condition.condition_id.in_(condition_ids)).order_by(Condition.condition_id)
    ).all()

def is_in_timetable(db, environment_id):
    return any(
        db.scalar(select(exists().where(model.environment_id == environment_id)))
        for model in (WeeklyTimetable, TimetableException)
    )
