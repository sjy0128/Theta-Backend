from category.enum import AttributeType
from common import Name, RequestModel, ResponseModel
from condition.schema import ConditionExpression

class AttributeRequest(RequestModel):
    attribute_id: int | None = None # 수정할 때 기존 속성을 가리킨다. 없으면 새 속성.
    name: Name
    attr_type: AttributeType
    is_required: bool = False

class CategoryRequest(RequestModel):
    name: Name
    default_condition: ConditionExpression | None = None
    attributes: list[AttributeRequest] = []

class AttributeResponse(ResponseModel):
    attribute_id: int
    name: str
    attr_type: AttributeType
    is_required: bool

class CategoryResponse(ResponseModel):
    category_id: int
    name: str
    default_condition: ConditionExpression | None
    attributes: list[AttributeResponse]
