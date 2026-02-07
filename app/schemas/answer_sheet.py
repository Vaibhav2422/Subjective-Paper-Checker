"""
Pydantic schemas for answer sheet models
"""
from typing import Optional
from datetime import datetime
from pydantic import BaseModel, Field, field_serializer

from app.models.answer_sheet import ProcessingStatus


class AnswerSheetBase(BaseModel):
    """Base schema for answer sheets"""
    student_id: str = Field(..., min_length=1, max_length=100)


class AnswerSheetCreate(AnswerSheetBase):
    """Schema for creating answer sheets"""
    file_path: str
    original_filename: str
    file_size: int
    mime_type: str


class AnswerSheet(AnswerSheetBase):
    """Schema for answer sheet responses"""
    id: str
    file_path: str
    original_filename: str
    file_size: int
    mime_type: str
    status: ProcessingStatus
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    @field_serializer('created_at', 'updated_at')
    def serialize_datetime(self, dt: Optional[datetime], _info):
        if dt is None:
            return None
        return dt.isoformat()
    
    class Config:
        from_attributes = True