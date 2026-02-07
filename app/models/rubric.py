"""
Rubric database models
"""
from sqlalchemy import Column, String, Integer, Text, Float, ForeignKey, JSON
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class Rubric(BaseModel):
    """Rubric model for storing evaluation criteria"""
    __tablename__ = "rubrics"
    
    name = Column(String(255), nullable=False)
    
    # Relationship to questions
    questions = relationship("Question", back_populates="rubric", cascade="all, delete-orphan")


class Question(BaseModel):
    """Question model within a rubric"""
    __tablename__ = "questions"
    
    rubric_id = Column(String, ForeignKey("rubrics.id"), nullable=False)
    question_number = Column(Integer, nullable=False)
    question_text = Column(Text, nullable=False)
    max_marks = Column(Integer, nullable=False)
    model_answer = Column(Text)
    
    # Relationships
    rubric = relationship("Rubric", back_populates="questions")
    key_points = relationship("KeyPoint", back_populates="question", cascade="all, delete-orphan")


class KeyPoint(BaseModel):
    """Key point model for question evaluation criteria"""
    __tablename__ = "key_points"
    
    question_id = Column(String, ForeignKey("questions.id"), nullable=False)
    description = Column(Text, nullable=False)
    marks = Column(Integer, nullable=False)
    keywords = Column(JSON)  # Store keywords as JSON array
    
    # Relationship
    question = relationship("Question", back_populates="key_points")