"""
Results API endpoints for evaluation results and manual overrides
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.results_service import get_results_service
from app.schemas.results import (
    EvaluationResultSchema,
    EvaluationSummarySchema,
    ManualOverrideRequest,
    ManualOverrideResponse,
    ProcessingDataSchema
)

router = APIRouter()


@router.get("/", response_model=List[EvaluationSummarySchema])
async def get_all_evaluations(
    skip: int = 0,
    limit: int = 100,
    student_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Get all evaluations with optional filtering
    
    Query parameters:
    - skip: Number of records to skip (pagination)
    - limit: Maximum number of records to return
    - student_id: Filter by student ID
    """
    results_service = get_results_service(db)
    
    evaluations = results_service.get_all_evaluations(
        skip=skip,
        limit=limit,
        student_id=student_id
    )
    
    return evaluations


@router.get("/{evaluation_id}", response_model=EvaluationResultSchema)
async def get_evaluation_results(
    evaluation_id: str,
    db: Session = Depends(get_db)
):
    """
    Get detailed evaluation results by ID
    
    Returns complete evaluation results including:
    - Student information
    - Rubric details
    - Per-question evaluations with marks
    - AI marks and manual overrides
    - Explanations and key point scores
    """
    results_service = get_results_service(db)
    
    result = results_service.get_evaluation_by_id(evaluation_id)
    
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Evaluation {evaluation_id} not found"
        )
    
    return result


@router.get("/answer-sheet/{answer_sheet_id}", response_model=List[EvaluationSummarySchema])
async def get_evaluations_by_answer_sheet(
    answer_sheet_id: str,
    db: Session = Depends(get_db)
):
    """
    Get all evaluations for a specific answer sheet
    
    Returns a list of evaluation summaries for the given answer sheet.
    """
    results_service = get_results_service(db)
    
    evaluations = results_service.get_evaluations_by_answer_sheet(answer_sheet_id)
    
    return evaluations


@router.put("/{evaluation_id}/override", response_model=ManualOverrideResponse)
async def apply_manual_override(
    evaluation_id: str,
    override_request: ManualOverrideRequest,
    db: Session = Depends(get_db)
):
    """
    Apply manual override to a question evaluation
    
    Allows teachers to manually adjust marks for a specific question.
    The original AI marks are preserved for reference.
    
    Request body should contain:
    - question_evaluation_id: ID of the question evaluation to override
    - new_marks: New marks to assign
    - explanation: Optional explanation for the override
    """
    results_service = get_results_service(db)
    
    # Get the question evaluation to retrieve previous marks
    from app.models.evaluation import QuestionEvaluation
    question_eval = db.query(QuestionEvaluation).filter(
        QuestionEvaluation.id == override_request.question_evaluation_id
    ).first()
    
    if not question_eval:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Question evaluation {override_request.question_evaluation_id} not found"
        )
    
    previous_marks = question_eval.marks_awarded
    
    try:
        success = results_service.apply_manual_override(
            question_evaluation_id=override_request.question_evaluation_id,
            new_marks=override_request.new_marks,
            explanation=override_request.explanation
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to apply manual override"
            )
        
        return ManualOverrideResponse(
            success=True,
            message="Manual override applied successfully",
            question_evaluation_id=override_request.question_evaluation_id,
            new_marks=override_request.new_marks,
            previous_marks=previous_marks
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/{evaluation_id}/export")
async def export_evaluation_results(
    evaluation_id: str,
    format: str = "json",
    db: Session = Depends(get_db)
):
    """
    Export evaluation results in specified format
    
    Supported formats:
    - json: JSON format (default)
    - csv: CSV format (future implementation)
    """
    results_service = get_results_service(db)
    
    result = results_service.get_evaluation_by_id(evaluation_id)
    
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Evaluation {evaluation_id} not found"
        )
    
    if format.lower() == "json":
        return result
    elif format.lower() == "csv":
        # Future implementation for CSV export
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="CSV export not yet implemented"
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported format: {format}"
        )


@router.get("/processing-data/{answer_sheet_id}", response_model=ProcessingDataSchema)
async def get_processing_data(
    answer_sheet_id: str,
    db: Session = Depends(get_db)
):
    """
    Get OCR and segmentation processing data for an answer sheet
    
    Returns:
    - OCR extracted text
    - Segmented answers by question number
    """
    results_service = get_results_service(db)
    
    processing_data = results_service.get_processing_data(answer_sheet_id)
    
    if not processing_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Processing data for answer sheet {answer_sheet_id} not found"
        )
    
    return processing_data
