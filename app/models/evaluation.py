"""
Evaluation database models
"""
from sqlalchemy import Column, String, Integer, Text, Float, ForeignKey, Boolean, JSON
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class Evaluation(BaseModel):
    """Evaluation model for storing evaluation results"""
    __tablename__ = "evaluations"
    
    answer_sheet_id = Column(String, ForeignKey("answer_sheets.id"), nullable=False)
    rubric_id = Column(String, ForeignKey("rubrics.id"), nullable=False)
    total_marks = Column(Integer, nullable=False, default=0)
    max_marks = Column(Integer, nullable=False, default=0)
    
    # Relationships
    answer_sheet = relationship("AnswerSheet", back_populates="evaluations")
    rubric = relationship("Rubric")
    question_evaluations = relationship("QuestionEvaluation", back_populates="evaluation", cascade="all, delete-orphan")


class QuestionEvaluation(BaseModel):
    """Question evaluation model for individual question results"""
    __tablename__ = "question_evaluations"
    
    evaluation_id = Column(String, ForeignKey("evaluations.id"), nullable=False)
    question_id = Column(String, ForeignKey("questions.id"), nullable=False)
    question_number = Column(Integer, nullable=False)
    student_answer = Column(Text)
    marks_awarded = Column(Integer, nullable=False, default=0)
    ai_marks = Column(Integer, nullable=False, default=0)
    max_marks = Column(Integer, nullable=False, default=0)
    manual_override = Column(Boolean, default=False)
    explanation = Column(Text)
    key_point_scores = Column(JSON)  # Store key point scores as JSON
    
    # Relationships
    evaluation = relationship("Evaluation", back_populates="question_evaluations")
    question = relationship("Question")