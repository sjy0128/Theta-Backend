from tests.api_test_case import ApiTestCase, all_of

class ScheduleApiTest(ApiTestCase):
    """월요일 16~18시 도서관(조명), 18~24시 기숙사(조명, 컴퓨터), 화요일 0~1시 기숙사"""

    def setUp(self):
        super().setUp()
        light = self.post('/conditions', name='조명')
        computer = self.post('/conditions', name='컴퓨터')
        library = self.post('/environments', name='도서관', condition_ids=[light['condition_id']])
        dormitory = self.post(
            '/environments', name='기숙사', condition_ids=[light['condition_id'], computer['condition_id']]
        )
        for weekday, start, end, environment in (
            (0, '16:00', '18:00', library), (0, '18:00', '24:00', dormitory), (1, '00:00', '01:00', dormitory)
        ):
            self.post(
                '/timetable/weekly', weekdays=[weekday], start_time=start, end_time=end,
                environment_id=environment['environment_id']
            )
        category = self.post('/categories', name='실기 공부')
        self.goal = self.post(
            '/goals', title='기출문제 풀기', category_id=category['category_id'],
            required_condition=all_of(light, computer)
        )

    def body(self, start, end, **extra):
        return {'goal_id': self.goal['goal_id'], 'start_at': f'{start}:00', 'end_at': f'{end}:00', **extra}

    def schedules(self, start='2027-01-04', end='2027-01-10'):
        return self.get(f'/schedules?start_date={start}&end_date={end}')

    def test_goal_can_have_several_schedules(self):
        first = self.post('/schedules', **self.body('2027-01-04T20:00', '2027-01-04T21:00'))
        second = self.post('/schedules', **self.body('2027-01-11T20:00', '2027-01-11T21:00'))

        goal = self.get('/goals')[0]
        self.assertEqual(goal['first_start_at'], '2027-01-04T20:00:00')
        self.assertEqual(goal['last_end_at'], '2027-01-11T21:00:00')
        self.assertEqual(self.schedules(), [first])
        self.assertEqual(self.schedules(end='2027-01-11'), [first, second])

    def test_unmet_time_needs_confirmation(self):
        body = self.body('2027-01-04T15:00', '2027-01-04T19:00')
        detail = self.post('/schedules', 409, **body)['detail']

        self.assertEqual(detail['code'], 'CONDITION_UNMET')
        self.assertEqual(detail['unmet'], [
            {
                'start_at': '2027-01-04T15:00:00', 'end_at': '2027-01-04T16:00:00',
                'environment': None, 'missing_conditions': []
            },
            {
                'start_at': '2027-01-04T16:00:00', 'end_at': '2027-01-04T18:00:00',
                'environment': '도서관', 'missing_conditions': ['컴퓨터']
            }
        ])
        self.assertEqual(self.schedules(), [])

        self.post('/schedules', **body, allow_unmet=True)
        self.assertEqual(len(self.schedules()), 1)

    def test_schedule_can_cross_midnight(self):
        self.post('/schedules', **self.body('2027-01-04T23:00', '2027-01-05T00:00'))
        self.post('/schedules', **self.body('2027-01-04T23:00', '2027-01-05T01:00'))
        detail = self.post('/schedules', 409, **self.body('2027-01-04T23:00', '2027-01-05T02:00'))['detail']

        self.assertEqual(
            [(row['start_at'], row['end_at']) for row in detail['unmet']],
            [('2027-01-05T01:00:00', '2027-01-05T02:00:00')]
        )
        # 자정에 끝난 일정은 다음 날 조회에 나오지 않는다.
        self.assertEqual(len(self.schedules('2027-01-05', '2027-01-05')), 1)

    def test_schedule_can_be_moved_completed_and_deleted(self):
        schedule = self.post('/schedules', **self.body('2027-01-04T18:00', '2027-01-04T19:00'))
        path = f'/schedules/{schedule["schedule_id"]}'

        self.put(path, 409, **self.body('2027-01-04T17:00', '2027-01-04T18:00'))
        self.assertEqual(self.schedules(), [schedule])

        moved = self.body('2027-01-04T17:00', '2027-01-04T18:00')
        self.put(path, **moved, allow_unmet=True)
        # 시간을 옮기지 않으면 완료 표시를 할 때 조건을 다시 묻지 않는다.
        self.assertTrue(self.put(path, **moved, is_completed=True)['is_completed'])

        self.delete(path)
        self.assertEqual(self.schedules(), [])

    def test_schedule_without_goal_needs_title_only(self):
        body = self.body('2027-01-06T10:00', '2027-01-06T11:00', goal_id=None)
        self.post('/schedules', 422, **body)
        self.assertEqual(self.post('/schedules', **body, title='동아리 회의')['title'], '동아리 회의')

    def test_overlapping_schedules_are_saved_in_mvp(self):
        self.post('/schedules', **self.body('2027-01-04T19:00', '2027-01-04T21:00'))
        self.post('/schedules', **self.body('2027-01-04T20:00', '2027-01-04T22:00'))
        self.assertEqual(len(self.schedules()), 2)

    def test_invalid_time_is_rejected(self):
        for start, end in (
            ('2027-01-04T20:00', '2027-01-04T20:00'), ('2027-01-04T20:00', '2027-01-04T19:00'),
            ('2027-01-04T20:00', '2027-02-04T20:00')
        ):
            with self.subTest(start=start, end=end):
                self.post('/schedules', 422, **self.body(start, end))
        self.post('/schedules', 422, **{
            **self.body('2027-01-04T20:00', '2027-01-04T21:00'), 'start_at': '2027-01-04T20:00:00Z'
        })
        self.post('/schedules', 404, **{**self.body('2027-01-04T20:00', '2027-01-04T21:00'), 'goal_id': 999})
