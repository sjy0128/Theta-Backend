from common import Name, RequestModel, ResponseModel
from condition.schema import ConditionResponse

class EnvironmentRequest(RequestModel):
    name: Name
    condition_ids: list[int] = []

class EnvironmentResponse(ResponseModel):
    environment_id: int
    name: str
    conditions: list[ConditionResponse]
