import unittest
from datetime import date, datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from category.enum import AttributeType
from db_connect import Base, build_engine
from models import (
    Attribute, Category, Condition, Environment, Goal, GoalAttributeValue,
    Schedule, TimetableException, WeeklyTimetable
)

class ModelTest(unittest.TestCase):
    def setUp(self):
        self.engine = build_engine('sqlite://')
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def save(self, *rows):
        self.db.add_all(rows)
        self.db.commit()

    def assert_rejected(self, row):
        self.db.add(row)
        with self.assertRaises(IntegrityError):
            self.db.commit()
        self.db.rollback()

    def test_mvp_scenario_can_be_stored(self):
        light, computer = Condition(name='조명'), Condition(name='컴퓨터')
        self.save(light, computer)

        expression = {'op': 'AND', 'args': [
            {'condition_id': light.condition_id}, {'condition_id': computer.condition_id}
        ]}
        certificate = Category(name='자격증')
        practice = Category(name='실기 공부', default_condition=expression, attributes=[
            Attribute(name='목표 회차', attr_type=AttributeType.NUMBER, is_required=True)
        ])
        dormitory = Environment(name='기숙사', conditions=[light, computer])
        bus = Environment(name='버스')
        self.save(certificate, practice, dormitory, bus)

        parent = Goal(title='컴퓨터활용능력', category_id=certificate.category_id)
        self.save(parent)
        goal = Goal(
            title='기출문제 풀기', category_id=practice.category_id, parent_goal_id=parent.goal_id,
            required_condition=practice.default_condition,
            attribute_values=[GoalAttributeValue(attribute_id=practice.attributes[0].attribute_id, value='5')]
        )
        self.save(
            goal,
            WeeklyTimetable(weekday=0, start_minute=1080, end_minute=1440, environment_id=dormitory.environment_id),
            TimetableException(
                exception_date=date(2027, 1, 4), start_minute=1140, end_minute=1200,
                environment_id=bus.environment_id
            )
        )
        for day in (4, 5):
            self.save(Schedule(
                goal_id=goal.goal_id, start_at=datetime(2027, 1, day, 20), end_at=datetime(2027, 1, day, 21)
            ))

        # 분류의 기본 조건을 바꿔도 이미 만든 목표의 조건은 그대로여야 한다.
        practice.default_condition = None
        self.db.commit()
        self.db.expire_all()

        self.assertIsNone(practice.default_condition)
        self.assertEqual(goal.required_condition, expression)
        self.assertEqual([c.name for c in dormitory.conditions], ['조명', '컴퓨터'])
        self.assertEqual(bus.conditions, [])
        self.assertEqual(self.db.query(Schedule).filter_by(goal_id=goal.goal_id).count(), 2)

    def test_invalid_time_range_is_rejected(self):
        environment = Environment(name='도서관')
        self.save(environment)
        environment_id = environment.environment_id

        for weekday, start, end in ((0, 600, 600), (0, 700, 600), (0, -1, 60), (0, 0, 1441), (7, 0, 60)):
            with self.subTest(weekday=weekday, start=start, end=end):
                self.assert_rejected(WeeklyTimetable(
                    weekday=weekday, start_minute=start, end_minute=end, environment_id=environment_id
                ))

    def test_schedule_needs_goal_or_title(self):
        time = {'start_at': datetime(2027, 1, 4, 20), 'end_at': datetime(2027, 1, 4, 21)}
        self.assert_rejected(Schedule(**time))
        self.save(Schedule(title='동아리 회의', **time))

    def test_rows_in_use_cannot_be_deleted(self):
        light = Condition(name='조명')
        category = Category(name='필기 공부')
        self.save(light, category)
        self.save(
            Environment(name='도서관', conditions=[light]),
            Goal(title='자습서 읽기', category_id=category.category_id)
        )

        for row in (light, category):
            with self.subTest(row=type(row).__name__):
                self.db.delete(row)
                with self.assertRaises(IntegrityError):
                    self.db.commit()
                self.db.rollback()

if __name__ == '__main__':
    unittest.main()
