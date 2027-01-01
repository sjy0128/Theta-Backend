from fastapi import HTTPException

from category.model import Attribute, Category
from common import commit_or_409, get_or_404
from condition.service import to_stored_expression
from goal import attribute_value, repository
from goal.model import Goal, GoalAttributeValue

def to_response(db, goal, periods=None):
    if periods is None:
        periods = repository.find_schedule_periods(db)
    first_start_at, last_end_at = periods.get(goal.goal_id, (None, None))
    return {
        'goal_id': goal.goal_id,
        'category_id': goal.category_id,
        'parent_goal_id': goal.parent_goal_id,
        'title': goal.title,
        'is_completed': goal.is_completed,
        'required_condition': goal.required_condition,
        'attribute_values': {
            row.attribute_id: attribute_value.deserialize(
                db.get(Attribute, row.attribute_id).attr_type, row.value
            )
            for row in goal.attribute_values
        },
        'first_start_at': first_start_at,
        'last_end_at': last_end_at
    }

def serialize_values(category, values):
    attributes = {attribute.attribute_id: attribute for attribute in category.attributes}
    unknown = values.keys() - attributes.keys()
    if unknown:
        raise HTTPException(422, f'이 분류의 속성이 아닙니다: {sorted(unknown)}')

    serialized = {}
    for attribute_id, attribute in attributes.items():
        value = values.get(attribute_id)
        if value is None or (isinstance(value, str) and not value.strip()):
            if attribute.is_required:
                raise HTTPException(422, f'필수 속성을 입력해야 합니다: {attribute.name}')
            continue
        try:
            serialized[attribute_id] = attribute_value.serialize(attribute.attr_type, value)
        except ValueError:
            raise HTTPException(422, f'속성값이 자료형과 맞지 않습니다: {attribute.name}')
    return serialized

def check_parent(db, parent_goal_id, goal_id=None):
    """상위 목표가 존재하고, 자기 자신이나 자신의 하위 목표가 아닌지 확인한다."""
    while parent_goal_id is not None:
        if parent_goal_id == goal_id:
            raise HTTPException(422, '자기 자신이나 하위 목표를 상위 목표로 지정할 수 없습니다.')
        parent_goal_id = get_or_404(db, Goal, parent_goal_id, '상위 목표').parent_goal_id

def get_goals(db):
    periods = repository.find_schedule_periods(db)
    return [to_response(db, goal, periods) for goal in repository.find_all(db)]

def create_goal(db, request):
    category = get_or_404(db, Category, request.category_id, '분류')
    check_parent(db, request.parent_goal_id)

    if 'required_condition' in request.model_fields_set:
        required_condition = to_stored_expression(db, request.required_condition)
    else:
        required_condition = category.default_condition

    goal = Goal(
        title=request.title,
        category_id=category.category_id,
        parent_goal_id=request.parent_goal_id,
        required_condition=required_condition,
        attribute_values=[
            GoalAttributeValue(attribute_id=attribute_id, value=value)
            for attribute_id, value in serialize_values(category, request.attribute_values).items()
        ]
    )
    db.add(goal)
    commit_or_409(db, '목표를 저장하지 못했습니다.')
    return to_response(db, goal)

def update_goal(db, goal_id, request):
    goal = get_or_404(db, Goal, goal_id, '목표')
    check_parent(db, request.parent_goal_id, goal_id)
    required_condition = to_stored_expression(db, request.required_condition)
    values = serialize_values(db.get(Category, goal.category_id), request.attribute_values)

    goal.title = request.title
    goal.parent_goal_id = request.parent_goal_id
    goal.is_completed = request.is_completed
    goal.required_condition = required_condition

    rows = {row.attribute_id: row for row in goal.attribute_values}
    for attribute_id, row in rows.items():
        if attribute_id not in values:
            goal.attribute_values.remove(row)
    for attribute_id, value in values.items():
        if attribute_id in rows:
            rows[attribute_id].value = value
        else:
            goal.attribute_values.append(GoalAttributeValue(attribute_id=attribute_id, value=value))

    commit_or_409(db, '목표를 저장하지 못했습니다.')
    return to_response(db, goal)

def delete_goal(db, goal_id):
    goal = get_or_404(db, Goal, goal_id, '목표')
    if repository.has_children(db, goal_id):
        raise HTTPException(409, '하위 목표가 있는 목표는 삭제할 수 없습니다.')
    if repository.has_schedules(db, goal_id):
        raise HTTPException(409, '일정이 있는 목표는 삭제할 수 없습니다.')

    db.delete(goal)
    commit_or_409(db, '사용 중인 목표는 삭제할 수 없습니다.')
