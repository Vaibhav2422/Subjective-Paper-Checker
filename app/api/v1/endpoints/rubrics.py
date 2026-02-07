"""
Rubric API endpoints
"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.rubric import Rubric, RubricCreate
from app.services.rubric_service import RubricService

router = APIRouter()


@router.post("/", response_model=Rubric, status_code=status.HTTP_201_CREATED)
async def create_rubric(
    rubric_data: RubricCreate,
    db: Session = Depends(get_db)
) -> Rubric:
    """Create a new rubric"""
    service = RubricService(db)
    return service.create_rubric(rubric_data)


@router.get("/", response_model=List[Rubric])
async def get_rubrics(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
) -> List[Rubric]:
    """Get all rubrics"""
    service = RubricService(db)
    return service.get_rubrics(skip=skip, limit=limit)


@router.get("/{rubric_id}", response_model=Rubric)
async def get_rubric(
    rubric_id: str,
    db: Session = Depends(get_db)
) -> Rubric:
    """Get a specific rubric by ID"""
    service = RubricService(db)
    rubric = service.get_rubric(rubric_id)
    if not rubric:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rubric not found"
        )
    return rubric


@router.put("/{rubric_id}", response_model=Rubric)
async def update_rubric(
    rubric_id: str,
    rubric_data: RubricCreate,
    db: Session = Depends(get_db)
) -> Rubric:
    """Update a rubric"""
    service = RubricService(db)
    rubric = service.update_rubric(rubric_id, rubric_data)
    if not rubric:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rubric not found"
        )
    return rubric


@router.delete("/{rubric_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_rubric(
    rubric_id: str,
    db: Session = Depends(get_db)
):
    """Delete a rubric"""
    service = RubricService(db)
    success = service.delete_rubric(rubric_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rubric not found"
        )