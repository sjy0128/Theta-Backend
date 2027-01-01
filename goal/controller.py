from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from db_connect import get_db
from goal import service
from goal.schema import GoalCreateRequest, GoalResponse, GoalUpdateRequest

router = APIRouter(prefix="/goals", tags=["Goals"])

@router.get("", response_model=list[GoalResponse])
def get_goals(db: Session = Depends(get_db)):
    return service.get_goals(db)

@router.post("", response_model=GoalResponse, status_code=201)
def create_goal(request: GoalCreateRequest, db: Session = Depends(get_db)):
    return service.create_goal(db, request)

@router.put("/{goal_id}", response_model=GoalResponse)
def update_goal(goal_id: int, request: GoalUpdateRequest, db: Session = Depends(get_db)):
    return service.update_goal(db, goal_id, request)

@router.delete("/{goal_id}", status_code=204)
def delete_goal(goal_id: int, db: Session = Depends(get_db)):
    service.delete_goal(db, goal_id)
