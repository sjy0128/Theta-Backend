from datetime import date
from math import isfinite

from category.enum import AttributeType

def serialize(attr_type, value):
    """자료형에 맞는 값인지 확인하고 DB에 저장할 문자열로 바꾼다. 맞지 않으면 ValueError."""
    is_number = isinstance(value, (int, float)) and not isinstance(value, bool)

    if attr_type == AttributeType.TEXT and isinstance(value, str):
        return value
    if attr_type == AttributeType.NUMBER and is_number and isfinite(value):
        return str(value)
    if attr_type == AttributeType.DATE and isinstance(value, str):
        return date.fromisoformat(value).isoformat()
    if attr_type == AttributeType.BOOLEAN and isinstance(value, bool):
        return 'true' if value else 'false'
    raise ValueError

def deserialize(attr_type, value):
    if attr_type == AttributeType.NUMBER:
        return float(value) if any(c in value for c in '.e') else int(value)
    if attr_type == AttributeType.BOOLEAN:
        return value == 'true'
    return value
