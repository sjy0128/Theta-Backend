from sqlalchemy import exists, select

from category.model import Category
from goal.model import Goal, GoalAttributeValue

def find_all(db):
    return db.scalars(select(Category).order_by(Category.category_id)).all()

def has_goals(db, category_id):
    return db.scalar(select(exists().where(Goal.category_id == category_id)))

def has_values(db, attribute_id):
    return db.scalar(select(exists().where(GoalAttributeValue.attribute_id == attribute_id)))
