"""
Answer sheet API endpoints
"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, BackgroundTasks
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.answer_sheet import AnswerSheet
from app.services.answer_sheet_service import AnswerSheetService
from app.services.workflow_orchestrator import get_workflow_orchestrator

router = APIRouter()


@router.post("/upload", response_model=AnswerSheet, status_code=status.HTTP_201_CREATED)
async def upload_answer_sheet(
    background_tasks: BackgroundTasks,
    student_id: str = Form(...),
    rubric_id: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
) -> AnswerSheet:
    """Upload an answer sheet and start processing"""
    service = AnswerSheetService(db)
    answer_sheet = await service.upload_answer_sheet(student_id, file)
    
    # Start background processing workflow
    orchestrator = get_workflow_orchestrator(db)
    background_tasks.add_task(
        orchestrator.process_answer_sheet,
        str(answer_sheet.id),
        rubric_id
    )
    
    return answer_sheet


@router.get("/", response_model=List[AnswerSheet])
async def get_answer_sheets(
    skip: int = 0,
    limit: int = 100,
    student_id: str = None,
    db: Session = Depends(get_db)
) -> List[AnswerSheet]:
    """Get answer sheets, optionally filtered by student ID"""
    service = AnswerSheetService(db)
    return service.get_answer_sheets(skip=skip, limit=limit, student_id=student_id)


@router.get("/{answer_sheet_id}", response_model=AnswerSheet)
async def get_answer_sheet(
    answer_sheet_id: str,
    db: Session = Depends(get_db)
) -> AnswerSheet:
    """Get a specific answer sheet by ID"""
    service = AnswerSheetService(db)
    answer_sheet = service.get_answer_sheet(answer_sheet_id)
    if not answer_sheet:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Answer sheet not found"
        )
    return answer_sheet


@router.get("/{answer_sheet_id}/status")
async def get_answer_sheet_status(
    answer_sheet_id: str,
    db: Session = Depends(get_db)
):
    """Get the processing status of a specific answer sheet"""
    orchestrator = get_workflow_orchestrator(db)
    status_info = orchestrator.get_processing_status(answer_sheet_id)
    
    if 'error' in status_info:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=status_info['error']
        )
    
    return status_info


@router.delete("/{answer_sheet_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_answer_sheet(
    answer_sheet_id: str,
    db: Session = Depends(get_db)
):
    """Delete an answer sheet"""
    service = AnswerSheetService(db)
    success = service.delete_answer_sheet(answer_sheet_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Answer sheet not found"
        )