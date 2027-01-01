from typing import Annotated

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, StringConstraints
from sqlalchemy.exc import IntegrityError

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]

class RequestModel(BaseModel):
    # 오타가 난 필드를 조용히 무시하지 않는다.
    model_config = ConfigDict(extra='forbid')

class ResponseModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

def get_or_404(db, model, row_id, label):
    row = db.get(model, row_id)
    if row is None:
        raise HTTPException(404, f'{label}을(를) 찾을 수 없습니다.')
    return row

def commit_or_409(db, message):
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, message)
