from datetime import datetime, time, timedelta

from condition.model import Condition
from condition.service import get_condition_ids
from environment.model import Environment
from goal.model import Goal
from timetable.calculator import DAY_MINUTES, find_unmet_ranges
from timetable.query import get_blocks_by_date, get_conditions_by_environment

def find_unmet(db, goal_id, start_at, end_at):
    """일정에서 목표의 조건을 만족하지 않는 시간대와 부족한 조건을 찾는다."""
    goal = None if goal_id is None else db.get(Goal, goal_id)
    if goal is None or goal.required_condition is None:
        return []

    conditions = get_conditions_by_environment(db)
    required = get_condition_ids(goal.required_condition)
    unmet = []

    for day, blocks in get_blocks_by_date(db, start_at.date(), end_at.date()).items():
        midnight = datetime.combine(day, time.min)
        start = max(0, (start_at - midnight) // timedelta(minutes=1))
        end = min(DAY_MINUTES, (end_at - midnight) // timedelta(minutes=1))

        for unmet_start, unmet_end, environment_id in find_unmet_ranges(
            blocks, goal.required_condition, conditions, start, end
        ):
            # 환경이 없으면 조건을 확인할 수 없으므로 environment와 missing_conditions를 비워 둔다.
            environment, missing = None, []
            if environment_id is not None:
                environment = db.get(Environment, environment_id).name
                missing = [db.get(Condition, i).name for i in sorted(required - conditions[environment_id])]
            unmet.append({
                'start_at': midnight + timedelta(minutes=unmet_start),
                'end_at': midnight + timedelta(minutes=unmet_end),
                'environment': environment,
                'missing_conditions': missing
            })
    return unmet
