from sqlalchemy import exists, select
from sqlalchemy.orm import selectinload

from goal.model import Goal
from schedule.model import Schedule

def find_all(db):
    return db.scalars(
        select(Goal).options(selectinload(Goal.attribute_values)).order_by(Goal.goal_id)
    ).all()

def has_children(db, goal_id):
    return db.scalar(select(exists().where(Goal.parent_goal_id == goal_id)))

def has_schedules(db, goal_id):
    return db.scalar(select(exists().where(Schedule.goal_id == goal_id)))
