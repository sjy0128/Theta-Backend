from datetime import datetime

from schedule.model import Schedule
from tests.api_test_case import ApiTestCase, all_of

class GoalApiTest(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.light = self.post('/conditions', name='조명')
        self.computer = self.post('/conditions', name='컴퓨터')
        self.practice = self.post('/categories', name='실기 공부', default_condition=all_of(self.light), attributes=[
            {'name': '목표 회차', 'attr_type': 'number', 'is_required': True},
            {'name': '시험일', 'attr_type': 'date'},
            {'name': '교재명', 'attr_type': 'text'},
            {'name': '신청 완료', 'attr_type': 'boolean'}
        ])
        self.round, self.exam, self.book, self.applied = [
            str(a['attribute_id']) for a in self.practice['attributes']
        ]

    def create_goal(self, status=201, **body):
        return self.post('/goals', status, **{
            'title': '기출문제 풀기', 'category_id': self.practice['category_id'],
            'attribute_values': {self.round: 5}, **body
        })

    def update_goal(self, goal, status=200, **changes):
        fields = ('title', 'parent_goal_id', 'is_completed', 'attribute_values', 'required_condition')
        return self.put(f'/goals/{goal["goal_id"]}', status, **{**{f: goal[f] for f in fields}, **changes})

    def update_category(self, status=200, **changes):
        body = {key: self.practice[key] for key in ('name', 'default_condition', 'attributes')}
        return self.put(f'/categories/{self.practice["category_id"]}', status, **{**body, **changes})

    def test_default_condition_is_copied_once(self):
        goal = self.create_goal()
        self.assertEqual(goal['required_condition'], all_of(self.light))

        self.update_category(default_condition=all_of(self.light, self.computer))

        self.assertEqual(self.get('/goals')[0]['required_condition'], all_of(self.light))
        self.assertEqual(self.create_goal()['required_condition'], all_of(self.light, self.computer))

    def test_condition_can_be_set_per_goal(self):
        self.assertIsNone(self.create_goal(required_condition=None)['required_condition'])

        goal = self.create_goal(required_condition=all_of(self.computer))
        self.assertEqual(goal['required_condition'], all_of(self.computer))

        self.update_goal(goal, required_condition=all_of(self.light, self.computer))
        self.assertEqual(self.get('/goals')[1]['required_condition'], all_of(self.light, self.computer))

    def test_child_has_own_category_and_condition(self):
        certificate = self.post('/categories', name='자격증', default_condition=all_of(self.computer))
        parent = self.post('/goals', title='컴퓨터활용능력', category_id=certificate['category_id'])
        child = self.create_goal(parent_goal_id=parent['goal_id'])

        self.assertEqual(child['parent_goal_id'], parent['goal_id'])
        self.assertNotEqual(child['category_id'], parent['category_id'])
        self.assertEqual(child['required_condition'], all_of(self.light))

        self.update_goal(parent, required_condition=None)
        self.assertEqual(self.get('/goals')[1]['required_condition'], all_of(self.light))

    def test_goal_hierarchy_cannot_loop(self):
        top = self.create_goal()
        middle = self.create_goal(parent_goal_id=top['goal_id'])
        bottom = self.create_goal(parent_goal_id=middle['goal_id'])

        for parent in (top, middle, bottom):
            self.update_goal(top, 422, parent_goal_id=parent['goal_id'])
        self.create_goal(404, parent_goal_id=999)

    def test_values_keep_their_types(self):
        values = {self.round: 2.5, self.exam: '2026-10-11', self.book: '123', self.applied: False}
        goal = self.create_goal(attribute_values=values)
        self.assertEqual(goal['attribute_values'], values)
        self.assertIs(goal['attribute_values'][self.applied], False)

        goal = self.update_goal(goal, attribute_values={self.round: 7, self.book: None})
        self.assertEqual(goal['attribute_values'], {self.round: 7})

    def test_invalid_values_are_rejected(self):
        for values in (
            {}, {self.round: None}, {self.round: '5'}, {self.round: True},
            {self.round: 5, self.exam: '2026-13-01'}, {self.round: 5, self.applied: 'true'}, {self.round: 5, '999': 1}
        ):
            with self.subTest(values=values):
                self.create_goal(422, attribute_values=values)

    def test_only_and_expression_of_existing_conditions_is_accepted(self):
        for expression in (
            {'op': 'OR', 'args': all_of(self.light)['args']},
            {'op': 'AND', 'args': []},
            {'op': 'AND', 'args': [all_of(self.light)]},
            {'op': 'AND', 'args': [{'condition_id': 999}]}
        ):
            with self.subTest(expression=expression):
                self.create_goal(422, required_condition=expression)

    def test_category_attributes_can_be_edited(self):
        goal = self.create_goal(attribute_values={self.round: 5, self.book: '기본서'})
        round_, _, book, _ = self.practice['attributes']

        self.update_category(409, attributes=[{**round_, 'attr_type': 'text'}])
        self.update_category(422, attributes=[round_, {**book, 'name': '목표 회차'}])
        # 교재명을 지우고 같은 이름으로 다시 만들면 이전 값은 남지 않는다.
        updated = self.update_category(attributes=[
            {**round_, 'name': '회차'}, {'name': '교재명', 'attr_type': 'text'}
        ])

        self.assertEqual([a['name'] for a in updated['attributes']], ['회차', '교재명'])
        self.assertEqual(self.get('/goals')[0]['attribute_values'], {self.round: 5})
        self.assertEqual(goal['goal_id'], self.get('/goals')[0]['goal_id'])

    def test_rows_in_use_cannot_be_deleted(self):
        parent = self.create_goal(required_condition=all_of(self.computer))
        child = self.create_goal(parent_goal_id=parent['goal_id'])
        with self.Session() as db:
            db.add(Schedule(
                goal_id=child['goal_id'], start_at=datetime(2027, 1, 4, 20), end_at=datetime(2027, 1, 4, 21)
            ))
            db.commit()

        self.delete(f'/conditions/{self.light["condition_id"]}', 409)
        self.delete(f'/conditions/{self.computer["condition_id"]}', 409)
        self.delete(f'/categories/{self.practice["category_id"]}', 409)
        self.delete(f'/goals/{parent["goal_id"]}', 409)
        self.delete(f'/goals/{child["goal_id"]}', 409)
        self.assertEqual(len(self.get('/goals')), 2)

    def test_unused_rows_can_be_deleted(self):
        goal = self.create_goal()
        self.delete(f'/goals/{goal["goal_id"]}')
        self.delete(f'/categories/{self.practice["category_id"]}')
        self.delete(f'/conditions/{self.light["condition_id"]}')
        self.assertEqual([c['name'] for c in self.get('/conditions')], ['컴퓨터'])

    def test_names_are_unique_and_not_blank(self):
        self.post('/conditions', 409, name='조명')
        self.post('/conditions', 422, name='  ')
        self.post('/categories', 409, name='실기 공부')
        self.put(f'/conditions/{self.light["condition_id"]}', 409, name='컴퓨터')
        self.assertEqual(self.put(f'/conditions/{self.light["condition_id"]}', name='밝은 조명')['name'], '밝은 조명')
