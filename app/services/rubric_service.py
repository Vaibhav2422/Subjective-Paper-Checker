"""
Rubric service for business logic
"""
from typing import List, Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.rubric import Rubric, Question, KeyPoint
from app.schemas.rubric import RubricCreate


class RubricService:
    """Service class for rubric operations"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def validate_rubric_data(self, rubric_data: RubricCreate) -> None:
        """
        Validate rubric data integrity
        Ensures key point marks don't exceed question max marks
        """
        for question_data in rubric_data.questions:
            # Calculate total key point marks for this question
            total_key_point_marks = sum(kp.marks for kp in question_data.key_points)
            
            # Validate that key point marks don't exceed max marks
            if total_key_point_marks > question_data.max_marks:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Question {question_data.question_number}: Total key point marks ({total_key_point_marks}) "
                           f"exceed maximum marks ({question_data.max_marks})"
                )
    
    def create_rubric(self, rubric_data: RubricCreate) -> Rubric:
        """Create a new rubric with questions and key points"""
        # Validate rubric data first
        self.validate_rubric_data(rubric_data)
        
        # Create rubric
        db_rubric = Rubric(name=rubric_data.name)
        self.db.add(db_rubric)
        self.db.flush()  # Get the ID
        
        # Create questions and key points
        for question_data in rubric_data.questions:
            db_question = Question(
                rubric_id=db_rubric.id,
                question_number=question_data.question_number,
                question_text=question_data.question_text,
                max_marks=question_data.max_marks,
                model_answer=question_data.model_answer
            )
            self.db.add(db_question)
            self.db.flush()  # Get the ID
            
            # Create key points
            for key_point_data in question_data.key_points:
                db_key_point = KeyPoint(
                    question_id=db_question.id,
                    description=key_point_data.description,
                    marks=key_point_data.marks,
                    keywords=key_point_data.keywords
                )
                self.db.add(db_key_point)
        
        self.db.commit()
        self.db.refresh(db_rubric)
        return db_rubric
    
    def get_rubrics(self, skip: int = 0, limit: int = 100) -> List[Rubric]:
        """Get all rubrics with pagination"""
        return self.db.query(Rubric).offset(skip).limit(limit).all()
    
    def get_rubric(self, rubric_id: str) -> Optional[Rubric]:
        """Get a specific rubric by ID"""
        return self.db.query(Rubric).filter(Rubric.id == rubric_id).first()
    
    def update_rubric(self, rubric_id: str, rubric_data: RubricCreate) -> Optional[Rubric]:
        """Update a rubric"""
        # Validate rubric data first
        self.validate_rubric_data(rubric_data)
        
        db_rubric = self.get_rubric(rubric_id)
        if not db_rubric:
            return None
        
        # Update rubric name
        db_rubric.name = rubric_data.name
        
        # Delete existing questions and key points (cascade will handle key points)
        self.db.query(Question).filter(Question.rubric_id == rubric_id).delete()
        
        # Create new questions and key points
        for question_data in rubric_data.questions:
            db_question = Question(
                rubric_id=db_rubric.id,
                question_number=question_data.question_number,
                question_text=question_data.question_text,
                max_marks=question_data.max_marks,
                model_answer=question_data.model_answer
            )
            self.db.add(db_question)
            self.db.flush()
            
            for key_point_data in question_data.key_points:
                db_key_point = KeyPoint(
                    question_id=db_question.id,
                    description=key_point_data.description,
                    marks=key_point_data.marks,
                    keywords=key_point_data.keywords
                )
                self.db.add(db_key_point)
        
        self.db.commit()
        self.db.refresh(db_rubric)
        return db_rubric
    
    def delete_rubric(self, rubric_id: str) -> bool:
        """Delete a rubric"""
        db_rubric = self.get_rubric(rubric_id)
        if not db_rubric:
            return False
        
        self.db.delete(db_rubric)
        self.db.commit()
        return True