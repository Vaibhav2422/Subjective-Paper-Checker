"""
Answer sheet database models
"""
from sqlalchemy import Column, String, Integer, Text, DateTime, Enum
from sqlalchemy.orm import relationship
import enum

from app.models.base import BaseModel


class ProcessingStatus(str, enum.Enum):
    """Processing status enumeration"""
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class AnswerSheet(BaseModel):
    """Answer sheet model for uploaded files"""
    __tablename__ = "answer_sheets"
    
    student_id = Column(String(100), nullable=False, index=True)
    file_path = Column(String(500), nullable=False)
    original_filename = Column(String(255), nullable=False)
    file_size = Column(Integer, nullable=False)
    mime_type = Column(String(100), nullable=False)
    status = Column(Enum(ProcessingStatus), default=ProcessingStatus.UPLOADED)
    
    # Processing status fields
    ocr_status = Column(Enum(ProcessingStatus), default=ProcessingStatus.UPLOADED)
    segmentation_status = Column(Enum(ProcessingStatus), default=ProcessingStatus.UPLOADED)
    evaluation_status = Column(Enum(ProcessingStatus), default=ProcessingStatus.UPLOADED)
    
    # Processing data fields
    ocr_text = Column(Text, nullable=True)
    ocr_confidence = Column(Integer, nullable=True)
    segmented_answers = Column(Text, nullable=True)  # JSON string
    segmentation_confidence = Column(Integer, nullable=True)
    error_message = Column(Text, nullable=True)
    
    # Relationships
    evaluations = relationship("Evaluation", back_populates="answer_sheet", cascade="all, delete-orphan")