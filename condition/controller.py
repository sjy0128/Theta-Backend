from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from condition import service
from condition.schema import ConditionRequest, ConditionResponse
from db_connect import get_db

router = APIRouter(prefix="/conditions", tags=["Conditions"])

@router.get("", response_model=list[ConditionResponse])
def get_conditions(db: Session = Depends(get_db)):
    return service.get_conditions(db)

@router.post("", response_model=ConditionResponse, status_code=201)
def create_condition(request: ConditionRequest, db: Session = Depends(get_db)):
    return service.create_condition(db, request)

@router.put("/{condition_id}", response_model=ConditionResponse)
def update_condition(condition_id: int, request: ConditionRequest, db: Session = Depends(get_db)):
    return service.update_condition(db, condition_id, request)

@router.delete("/{condition_id}", status_code=204)
def delete_condition(condition_id: int, db: Session = Depends(get_db)):
    service.delete_condition(db, condition_id)
