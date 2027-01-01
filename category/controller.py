from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from category import service
from category.schema import CategoryRequest, CategoryResponse
from db_connect import get_db

router = APIRouter(prefix="/categories", tags=["Categories"])

@router.get("", response_model=list[CategoryResponse])
def get_categories(db: Session = Depends(get_db)):
    return service.get_categories(db)

@router.post("", response_model=CategoryResponse, status_code=201)
def create_category(request: CategoryRequest, db: Session = Depends(get_db)):
    return service.create_category(db, request)

@router.put("/{category_id}", response_model=CategoryResponse)
def update_category(category_id: int, request: CategoryRequest, db: Session = Depends(get_db)):
    return service.update_category(db, category_id, request)

@router.delete("/{category_id}", status_code=204)
def delete_category(category_id: int, db: Session = Depends(get_db)):
    service.delete_category(db, category_id)
