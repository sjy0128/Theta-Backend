from fastapi import HTTPException

from common import commit_or_409, get_or_404
from condition import repository
from condition.model import Condition

DUPLICATED = '같은 이름의 조건이 이미 있습니다.'

def get_condition_ids(expression):
    if expression is None:
        return set()
    if 'condition_id' in expression:
        return {expression['condition_id']}
    return set().union(*(get_condition_ids(arg) for arg in expression['args']))

def to_stored_expression(db, expression):
    """요청의 조건식에 쓰인 조건이 모두 있는지 확인하고 저장할 형태로 바꾼다."""
    if expression is None:
        return None

    stored = expression.model_dump()
    condition_ids = get_condition_ids(stored)
    missing = condition_ids - repository.find_existing_ids(db, condition_ids)
    if missing:
        raise HTTPException(422, f'존재하지 않는 조건입니다: {sorted(missing)}')
    return stored

def get_conditions(db):
    return repository.find_all(db)

def create_condition(db, request):
    condition = Condition(name=request.name)
    db.add(condition)
    commit_or_409(db, DUPLICATED)
    return condition

def update_condition(db, condition_id, request):
    condition = get_or_404(db, Condition, condition_id, '조건')
    condition.name = request.name
    commit_or_409(db, DUPLICATED)
    return condition

def delete_condition(db, condition_id):
    condition = get_or_404(db, Condition, condition_id, '조건')

    # 조건식은 JSON이라 외래 키로 보호되지 않으므로 직접 확인한다.
    expressions = [*repository.find_category_expressions(db), *repository.find_goal_expressions(db)]
    users = list(repository.find_environment_names(db, condition_id))
    users += [name for name, expression in expressions if condition_id in get_condition_ids(expression)]
    if users:
        raise HTTPException(409, f'사용 중인 조건은 삭제할 수 없습니다: {", ".join(users)}')

    db.delete(condition)
    commit_or_409(db, '사용 중인 조건은 삭제할 수 없습니다.')
