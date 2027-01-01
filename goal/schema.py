from pydantic import NaiveDatetime

from common import RequestModel, ResponseModel, Title
from condition.schema import ConditionExpression

AttributeValue = bool | int | float | str

class GoalCreateRequest(RequestModel):
    title: Title
    category_id: int
    parent_goal_id: int | None = None
    attribute_values: dict[int, AttributeValue | None] = {}
    # 보내지 않으면 분류의 기본 조건을 복사하고, null을 보내면 조건 없이 만든다.
    required_condition: ConditionExpression | None = None

class GoalUpdateRequest(RequestModel):
    title: Title
    parent_goal_id: int | None
    is_completed: bool
    attribute_values: dict[int, AttributeValue | None]
    required_condition: ConditionExpression | None

class GoalResponse(ResponseModel):
    goal_id: int
    category_id: int
    parent_goal_id: int | None
    title: str
    is_completed: bool
    attribute_values: dict[int, AttributeValue]
    required_condition: ConditionExpression | None
    # 이 목표에 등록한 첫 일정의 시작과 마지막 일정의 끝. 하위 목표의 일정은 포함하지 않는다.
    first_start_at: NaiveDatetime | None
    last_end_at: NaiveDatetime | None
