# 모든 테이블을 Base.metadata에 등록하기 위해 모델을 한곳에서 불러온다.
from category.model import Attribute, Category
from condition.model import Condition
from environment.model import Environment, EnvironmentCondition
from goal.model import Goal, GoalAttributeValue
from schedule.model import Schedule
from timetable.model import TimetableException, WeeklyTimetable
