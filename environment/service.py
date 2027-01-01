from fastapi import HTTPException

from common import commit_or_409, get_or_404
from environment import repository
from environment.model import Environment
from schedule.impact import apply_environment_change

DUPLICATED = '같은 이름의 환경이 이미 있습니다.'
IN_USE = '시간표에서 사용 중인 환경은 삭제할 수 없습니다.'

def get_selected_conditions(db, condition_ids):
    conditions = repository.find_conditions(db, condition_ids)
    missing = set(condition_ids) - {condition.condition_id for condition in conditions}
    if missing:
        raise HTTPException(422, f'존재하지 않는 조건입니다: {sorted(missing)}')
    return list(conditions)

def get_environments(db):
    return repository.find_all(db)

def create_environment(db, request):
    environment = Environment(name=request.name, conditions=get_selected_conditions(db, request.condition_ids))
    db.add(environment)
    commit_or_409(db, DUPLICATED)
    return environment

def update_environment(db, environment_id, request, schedule_action):
    environment = get_or_404(db, Environment, environment_id, '환경')
    conditions = get_selected_conditions(db, request.condition_ids)
    with apply_environment_change(db, schedule_action, DUPLICATED):
        environment.conditions = conditions
        environment.name = request.name
    return environment

def delete_environment(db, environment_id):
    environment = get_or_404(db, Environment, environment_id, '환경')
    if repository.is_in_timetable(db, environment_id):
        raise HTTPException(409, IN_USE)

    db.delete(environment)
    commit_or_409(db, IN_USE)
