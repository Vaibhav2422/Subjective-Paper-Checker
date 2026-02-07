"""
Evaluation API endpoints
"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db

router = APIRouter()


@router.get("/")
async def get_evaluations(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Get evaluations - placeholder endpoint"""
    return {"message": "Evaluations endpoint - to be implemented in later tasks"}


@router.get("/{evaluation_id}")
async def get_evaluation(
    evaluation_id: str,
    db: Session = Depends(get_db)
):
    """Get a specific evaluation - placeholder endpoint"""
    return {"message": f"Evaluation {evaluation_id} - to be implemented in later tasks"}