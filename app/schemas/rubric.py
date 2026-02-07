"""
Pydantic schemas for rubric models
"""
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, Field, field_serializer


class KeyPointBase(BaseModel):
    """Base schema for key points"""
    description: str = Field(..., min_length=1, max_length=1000)
    marks: int = Field(..., ge=0)
    keywords: Optional[List[str]] = None


class KeyPointCreate(KeyPointBase):
    """Schema for creating key points"""
    pass


class KeyPoint(KeyPointBase):
    """Schema for key point responses"""
    id: str
    question_id: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    @field_serializer('created_at', 'updated_at')
    def serialize_datetime(self, dt: Optional[datetime], _info):
        if dt is None:
            return None
        return dt.isoformat()
    
    class Config:
        from_attributes = True


class QuestionBase(BaseModel):
    """Base schema for questions"""
    question_number: int = Field(..., ge=1)
    question_text: str = Field(..., min_length=1, max_length=2000)
    max_marks: int = Field(..., ge=1)
    model_answer: Optional[str] = None


class QuestionCreate(QuestionBase):
    """Schema for creating questions"""
    key_points: List[KeyPointCreate] = Field(..., min_items=1)


class Question(QuestionBase):
    """Schema for question responses"""
    id: str
    rubric_id: str
    key_points: List[KeyPoint] = []
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    @field_serializer('created_at', 'updated_at')
    def serialize_datetime(self, dt: Optional[datetime], _info):
        if dt is None:
            return None
        return dt.isoformat()
    
    class Config:
        from_attributes = True


class RubricBase(BaseModel):
    """Base schema for rubrics"""
    name: str = Field(..., min_length=1, max_length=255)


class RubricCreate(RubricBase):
    """Schema for creating rubrics"""
    questions: List[QuestionCreate] = Field(..., min_items=1)


class Rubric(RubricBase):
    """Schema for rubric responses"""
    id: str
    questions: List[Question] = []
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    @field_serializer('created_at', 'updated_at')
    def serialize_datetime(self, dt: Optional[datetime], _info):
        if dt is None:
            return None
        return dt.isoformat()
    
    class Config:
        from_attributes = True