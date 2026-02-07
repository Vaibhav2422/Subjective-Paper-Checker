"""
Pydantic schemas for results API
"""
from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field


class KeyPointScoreSchema(BaseModel):
    """Schema for key point score"""
    key_point_id: str
    description: str
    max_marks: int
    similarity_score: float
    marks_awarded: int
    matched_text: str = ""


class QuestionEvaluationSchema(BaseModel):
    """Schema for question evaluation"""
    id: str
    question_id: str
    question_number: Optional[int] = None
    question_text: Optional[str] = None
    student_answer: Optional[str] = None
    marks_awarded: int
    ai_marks: int
    manual_override: bool
    explanation: Optional[str] = None
    key_point_scores: Optional[List[Dict[str, Any]]] = None
    max_marks: Optional[int] = None


class EvaluationResultSchema(BaseModel):
    """Schema for complete evaluation result"""
    id: str
    answer_sheet_id: str
    student_id: str
    rubric_id: str
    rubric_name: str
    total_marks: int
    max_marks: int
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    question_evaluations: List[QuestionEvaluationSchema]


class EvaluationSummarySchema(BaseModel):
    """Schema for evaluation summary (list view)"""
    id: str
    rubric_id: str
    rubric_name: Optional[str] = None
    total_marks: int
    max_marks: int
    created_at: Optional[str] = None


class ManualOverrideRequest(BaseModel):
    """Schema for manual override request"""
    question_evaluation_id: str = Field(..., description="ID of the question evaluation to override")
    new_marks: int = Field(..., ge=0, description="New marks to assign (must be non-negative)")
    explanation: Optional[str] = Field(None, description="Optional explanation for the override")


class ManualOverrideResponse(BaseModel):
    """Schema for manual override response"""
    success: bool
    message: str
    question_evaluation_id: str
    new_marks: int
    previous_marks: int


class ProcessingDataSchema(BaseModel):
    """Schema for processing data"""
    ocr_text: Optional[str] = None
    segmented_answers: Optional[Dict[int, str]] = None
