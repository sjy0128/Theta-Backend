from sqlalchemy import select

from category.model import Category
from condition.model import Condition
from environment.model import Environment, EnvironmentCondition
from goal.model import Goal

def find_all(db):
    return db.scalars(select(Condition).order_by(Condition.condition_id)).all()

def find_existing_ids(db, condition_ids):
    return set(db.scalars(select(Condition.condition_id).where(Condition.condition_id.in_(condition_ids))))

def find_environment_names(db, condition_id):
    return db.scalars(
        select(Environment.name).join(EnvironmentCondition).where(EnvironmentCondition.condition_id == condition_id)
    ).all()

def find_category_expressions(db):
    return db.execute(select(Category.name, Category.default_condition)).all()

def find_goal_expressions(db):
    return db.execute(select(Goal.title, Goal.required_condition)).all()
