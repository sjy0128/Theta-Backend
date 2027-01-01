from typing import Literal

from pydantic import Field

from common import Name, RequestModel, ResponseModel

class ConditionRequest(RequestModel):
    name: Name

class ConditionResponse(ResponseModel):
    condition_id: int
    name: str

class ConditionRef(RequestModel):
    condition_id: int

class ConditionExpression(RequestModel):
    # MVP에서는 AND만 받는다. OR, NOT과 중첩은 op와 args의 타입을 넓혀 추가한다.
    op: Literal['AND']
    args: list[ConditionRef] = Field(min_length=1)
