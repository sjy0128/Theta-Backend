from datetime import datetime
from unittest.mock import patch

from tests.api_test_case import ApiTestCase, all_of

class ScheduleImpactTest(ApiTestCase):
    """월요일 18~21시 기숙사(조명, 컴퓨터)에 기출문제와 자습서 일정을 잡아 둔 상태에서 시간표를 바꾼다."""

    def setUp(self):
        super().setUp()
        clock = patch('schedule.impact.now', return_value=datetime(2027, 1, 2))
        self.now = clock.start()
        self.addCleanup(clock.stop)

        self.light = self.post('/conditions', name='조명')
        self.computer = self.post('/conditions', name='컴퓨터')
        self.dormitory = self.create_environment('기숙사', self.light, self.computer)
        self.library = self.create_environment('도서관', self.light)
        self.bus = self.create_environment('버스')
        body = self.weekly_body(self.dormitory)
        self.weekly = self.post('/timetable/weekly', weekdays=[body.pop('weekday')], **body)[0]

        category = self.post('/categories', name='공부')['category_id']
        practice = self.post(
            '/goals', title='기출문제 풀기', category_id=category, required_condition=all_of(self.computer)
        )
        reading = self.post('/goals', title='자습서 읽기', category_id=category, required_condition=all_of(self.light))
        self.practice = self.create_schedule(practice, '2027-01-04', '19:00', '20:00')
        self.reading = self.create_schedule(reading, '2027-01-04', '19:30', '20:30')
        self.next_week = self.create_schedule(practice, '2027-01-11', '19:00', '20:00')

    def create_environment(self, name, *conditions):
        return self.post('/environments', name=name, condition_ids=[c['condition_id'] for c in conditions])

    def create_schedule(self, goal, day, start, end):
        return self.post('/schedules', goal_id=goal['goal_id'], start_at=f'{day}T{start}:00', end_at=f'{day}T{end}:00')

    def weekly_body(self, environment):
        return {
            'weekday': 0, 'start_time': '18:00', 'end_time': '21:00', 'environment_id': environment['environment_id']
        }

    def exception_body(self, environment):
        return {
            'exception_date': '2027-01-04', 'start_time': '19:00', 'end_time': '20:00',
            'environment_id': environment['environment_id']
        }

    def affected(self, detail):
        self.assertEqual(detail['detail']['code'], 'SCHEDULES_AFFECTED')
        return [s['schedule_id'] for s in detail['detail']['schedules']]

    def schedules(self):
        return {s['schedule_id']: s for s in self.get('/schedules?start_date=2027-01-04&end_date=2027-01-11')}

    def ids(self, *schedules):
        return [s['schedule_id'] for s in schedules]

    def test_change_is_held_and_affected_schedules_are_listed(self):
        detail = self.post('/timetable/exceptions', 409, **self.exception_body(self.bus))

        self.assertEqual(self.affected(detail), self.ids(self.practice, self.reading))
        first, second = detail['detail']['schedules']
        self.assertEqual(first['title'], '기출문제 풀기')
        self.assertEqual(first['unmet'], [{
            'start_at': '2027-01-04T19:00:00', 'end_at': '2027-01-04T20:00:00',
            'environment': '버스', 'missing_conditions': ['컴퓨터']
        }])
        self.assertEqual(second['unmet'][0]['start_at'], '2027-01-04T19:30:00')

        # 선택하기 전에는 시간표도 일정도 바뀌지 않는다.
        self.assertEqual(self.get('/timetable/exceptions?start_date=2027-01-04&end_date=2027-01-04'), [])
        self.assertTrue(all(s['unmet'] == [] for s in self.schedules().values()))

    def test_keep_leaves_warning(self):
        exception = self.post('/timetable/exceptions?schedule_action=keep', **self.exception_body(self.bus))
        schedules = self.schedules()
        self.assertEqual(len(schedules), 3)
        self.assertEqual(schedules[self.practice['schedule_id']]['unmet'][0]['missing_conditions'], ['컴퓨터'])
        self.assertEqual(schedules[self.next_week['schedule_id']]['unmet'], [])

        # 이미 경고 중인 일정은 더 나빠지지 않는 변경에서 다시 묻지 않고, 원래대로 돌리면 경고가 사라진다.
        path = f'/timetable/exceptions/{exception["timetable_exception_id"]}'
        self.put(path, **self.exception_body(self.library))
        self.delete(path)
        self.assertEqual(self.schedules()[self.practice['schedule_id']]['unmet'], [])

    def test_delete_removes_only_affected_schedules(self):
        self.post('/timetable/exceptions?schedule_action=delete', **self.exception_body(self.library))
        self.assertEqual(list(self.schedules()), self.ids(self.reading, self.next_week))

    def test_weekly_and_environment_changes_are_checked(self):
        path = f'/timetable/weekly/{self.weekly["weekly_timetable_id"]}'
        practices = self.ids(self.practice, self.next_week)
        self.assertEqual(self.affected(self.put(path, 409, **self.weekly_body(self.library))), practices)
        self.assertEqual(
            self.affected(self.delete(path, 409)), self.ids(self.practice, self.reading, self.next_week)
        )

        environment = f'/environments/{self.dormitory["environment_id"]}'
        body = {'name': '기숙사', 'condition_ids': [self.light['condition_id']]}
        self.assertEqual(self.affected(self.put(environment, 409, **body)), practices)
        self.assertEqual(len(self.get('/environments')[0]['conditions']), 2)
        self.put(f'{environment}?schedule_action=delete', **body)
        self.assertEqual(list(self.schedules()), self.ids(self.reading))
        self.put(environment, 409, name='버스', condition_ids=[])

    def test_past_and_completed_schedules_are_ignored(self):
        fields = ('goal_id', 'start_at', 'end_at')
        self.put(
            f'/schedules/{self.practice["schedule_id"]}', **{f: self.practice[f] for f in fields}, is_completed=True
        )
        detail = self.post('/timetable/exceptions', 409, **self.exception_body(self.bus))
        self.assertEqual(self.affected(detail), self.ids(self.reading))

        self.now.return_value = datetime(2027, 1, 5)
        self.post('/timetable/exceptions', **self.exception_body(self.bus))
        self.assertEqual(self.schedules()[self.practice['schedule_id']]['unmet'], [])
