from tests.api_test_case import ApiTestCase, all_of

MONDAY, NEXT_MONDAY = '2027-01-04', '2027-01-11'

class TimetableApiTest(ApiTestCase):
    """기능 명세의 월요일 시간표: 16~18시 도서관(조명), 18~21시 기숙사(조명, 컴퓨터)"""

    def setUp(self):
        super().setUp()
        self.light = self.post('/conditions', name='조명')
        self.computer = self.post('/conditions', name='컴퓨터')
        self.library = self.create_environment('도서관', self.light)
        self.dormitory = self.create_environment('기숙사', self.light, self.computer)
        self.bus = self.create_environment('버스')
        self.library_slot = self.create_weekly('16:00', '18:00', self.library)
        self.dormitory_slot = self.create_weekly('18:00', '21:00', self.dormitory)

        category = self.post('/categories', name='공부')
        self.category_id = category['category_id']
        self.reading = self.create_goal('자습서 읽기', all_of(self.light))
        self.practice = self.create_goal('기출문제 풀기', all_of(self.light, self.computer))

    def create_environment(self, name, *conditions):
        return self.post('/environments', name=name, condition_ids=[c['condition_id'] for c in conditions])

    def create_goal(self, title, expression):
        return self.post('/goals', title=title, category_id=self.category_id, required_condition=expression)

    def create_weekly(self, start, end, environment, status=201, weekday=0):
        rows = self.post(
            '/timetable/weekly', status, weekdays=[weekday], start_time=start, end_time=end,
            environment_id=environment['environment_id']
        )
        return rows[0] if status == 201 else rows

    def create_exception(self, start, end, environment, status=201, day=MONDAY):
        return self.post(
            '/timetable/exceptions', status, exception_date=day, start_time=start, end_time=end,
            environment_id=environment['environment_id']
        )

    def available(self, goal, day=MONDAY, end=None):
        rows = self.get(
            f'/timetable/available-times?goal_id={goal["goal_id"]}&start_date={day}&end_date={end or day}'
        )
        return [f'{row["start_time"]}~{row["end_time"]}' for row in rows]

    def timetable(self, day=MONDAY):
        names = {e['environment_id']: e['name'] for e in self.get('/environments')}
        return [
            (row['start_time'], row['end_time'], names[row['environment_id']], row['is_exception'])
            for row in self.get(f'/timetable?start_date={day}&end_date={day}')
        ]

    def test_mvp_scenario(self):
        self.assertEqual(self.available(self.reading), ['16:00~21:00'])
        self.assertEqual(self.available(self.practice), ['18:00~21:00'])

        exception = self.create_exception('19:00', '20:00', self.bus)

        self.assertEqual(self.available(self.reading), ['16:00~19:00', '20:00~21:00'])
        self.assertEqual(self.available(self.practice), ['18:00~19:00', '20:00~21:00'])
        self.assertEqual(self.timetable(), [
            ('16:00', '18:00', '도서관', False), ('18:00', '19:00', '기숙사', False),
            ('19:00', '20:00', '버스', True), ('20:00', '21:00', '기숙사', False)
        ])

        # 다음 월요일에는 원래 시간표가 적용된다.
        self.assertEqual(self.available(self.reading, NEXT_MONDAY), ['16:00~21:00'])
        self.assertEqual(self.available(self.practice, NEXT_MONDAY), ['18:00~21:00'])

        # 예외를 지우면 이번 월요일도 원래대로 돌아온다.
        self.delete(f'/timetable/exceptions/{exception["timetable_exception_id"]}')
        self.assertEqual(self.available(self.practice), ['18:00~21:00'])

    def test_exception_can_cover_several_blocks_and_empty_time(self):
        self.create_exception('17:00', '22:00', self.dormitory)
        self.assertEqual(self.timetable(), [
            ('16:00', '17:00', '도서관', False), ('17:00', '22:00', '기숙사', True)
        ])
        self.assertEqual(self.available(self.practice), ['17:00~22:00'])

    def test_exception_can_replace_whole_day(self):
        self.create_exception('00:00', '24:00', self.bus)
        self.assertEqual(self.timetable(), [('00:00', '24:00', '버스', True)])
        self.assertEqual(self.available(self.reading), [])

    def test_range_query_covers_each_date(self):
        self.create_exception('19:00', '20:00', self.bus)
        self.assertEqual(
            self.available(self.practice, MONDAY, NEXT_MONDAY), ['18:00~19:00', '20:00~21:00', '18:00~21:00']
        )
        query = f'/timetable/available-times?goal_id={self.practice["goal_id"]}'
        self.get(f'{query}&start_date={NEXT_MONDAY}&end_date={MONDAY}', 422)
        self.get(f'{query}&start_date=2027-01-01&end_date=2027-12-31', 422)

    def test_goal_without_condition_is_always_available(self):
        self.assertEqual(self.available(self.create_goal('일정 정리', None)), ['00:00~24:00'])

    def test_condition_can_exclude_class_time(self):
        # 수업 중에는 나갈 수 없고 점심시간에는 나갈 수 있다면, 산책은 점심시간에만 가능하다.
        outside = self.post('/conditions', name='외출 가능')
        self.create_weekly('09:00', '12:00', self.create_environment('수업', self.light))
        self.create_weekly('12:00', '13:00', self.create_environment('점심시간', self.light, outside))
        walk = self.create_goal('산책', all_of(outside))
        self.assertEqual(self.available(walk), ['12:00~13:00'])

    def test_changing_environment_changes_result(self):
        self.put(f'/environments/{self.library["environment_id"]}', name='도서관', condition_ids=[
            self.light['condition_id'], self.computer['condition_id']
        ])
        self.assertEqual(self.available(self.practice), ['16:00~21:00'])

    def test_overlapping_slots_are_rejected(self):
        self.create_weekly('17:59', '18:30', self.bus, 409)
        self.create_weekly('15:00', '16:00', self.bus)
        self.create_weekly('17:59', '18:30', self.bus, weekday=1)
        self.create_exception('19:00', '20:00', self.bus)
        self.create_exception('19:30', '20:30', self.bus, 409)
        self.create_exception('19:30', '20:30', self.bus, day=NEXT_MONDAY)

    def test_slot_can_be_updated(self):
        path = f'/timetable/weekly/{self.dormitory_slot["weekly_timetable_id"]}'
        body = {'weekday': 0, 'end_time': '24:00', 'environment_id': self.dormitory['environment_id']}

        self.assertEqual(self.put(path, start_time='18:30', **body)['end_time'], '24:00')
        self.put(path, 409, start_time='17:00', **body)
        self.assertEqual(self.available(self.practice), ['18:30~24:00'])

    def test_invalid_time_is_rejected(self):
        for start, end in (('18:00', '18:00'), ('19:00', '18:00'), ('9:00', '10:00'), ('23:00', '24:01'), (60, 120)):
            with self.subTest(start=start, end=end):
                self.create_weekly(start, end, self.bus, 422, weekday=2)
        self.create_weekly('10:00', '11:00', self.bus, 422, weekday=7)
        self.create_weekly('10:00', '11:00', {'environment_id': 999}, 404)

    def test_environment_in_timetable_cannot_be_deleted(self):
        path = f'/environments/{self.library["environment_id"]}'
        self.delete(path, 409)
        self.delete(f'/timetable/weekly/{self.library_slot["weekly_timetable_id"]}')
        self.delete(path)
        self.post('/environments', 422, name='교실', condition_ids=[999])
        self.post('/environments', 409, name='버스')

    def test_several_weekdays_are_registered_together(self):
        body = {'start_time': '12:00', 'end_time': '13:00', 'environment_id': self.bus['environment_id']}
        rows = self.post('/timetable/weekly', weekdays=[4, 0, 1, 2, 3, 0], **body)
        self.assertEqual([row['weekday'] for row in rows], [0, 1, 2, 3, 4])

        # 금요일이 겹치므로 토요일도 등록되지 않는다.
        detail = self.post('/timetable/weekly', 409, weekdays=[4, 5], **body)['detail']
        self.assertEqual(detail, '이미 등록한 금요일 12:00~13:00 구간과 겹칩니다.')
        self.assertNotIn(5, [row['weekday'] for row in self.get('/timetable/weekly')])
        self.post('/timetable/weekly', 422, weekdays=[], **body)
