"""
Results service for managing evaluation results and manual overrides
"""
from typing import Optional, List, Dict
import logging
from sqlalchemy.orm import Session, joinedload
from sqlalchemy.exc import SQLAlchemyError

from app.models.evaluation import Evaluation, QuestionEvaluation
from app.models.answer_sheet import AnswerSheet
from app.models.rubric import Rubric, Question
from app.services.evaluation_service import AnswerSheetEvaluation, EvaluationResult

logger = logging.getLogger(__name__)


class ResultsService:
    """Service for managing evaluation results and manual overrides"""
    
    def __init__(self, db: Session):
        """
        Initialize the results service
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
    
    def save_evaluation_results(self, evaluation_data: AnswerSheetEvaluation) -> str:
        """
        Save evaluation results to the database
        
        Args:
            evaluation_data: AnswerSheetEvaluation object containing results
            
        Returns:
            Evaluation ID
            
        Raises:
            ValueError: If answer sheet or rubric not found
            SQLAlchemyError: If database operation fails
        """
        try:
            # Verify answer sheet exists
            answer_sheet = self.db.query(AnswerSheet).filter(
                AnswerSheet.id == evaluation_data.answer_sheet_id
            ).first()
            
            if not answer_sheet:
                raise ValueError(f"Answer sheet {evaluation_data.answer_sheet_id} not found")
            
            # Verify rubric exists
            rubric = self.db.query(Rubric).filter(
                Rubric.id == evaluation_data.rubric_id
            ).first()
            
            if not rubric:
                raise ValueError(f"Rubric {evaluation_data.rubric_id} not found")
            
            # Create evaluation record
            evaluation = Evaluation(
                answer_sheet_id=evaluation_data.answer_sheet_id,
                rubric_id=evaluation_data.rubric_id,
                total_marks=evaluation_data.total_marks,
                max_marks=evaluation_data.max_marks
            )
            
            self.db.add(evaluation)
            self.db.flush()  # Get evaluation ID
            
            # Create question evaluation records
            for question_result in evaluation_data.question_results:
                question_eval = QuestionEvaluation(
                    evaluation_id=evaluation.id,
                    question_id=question_result.question_id,
                    student_answer="",  # Will be set separately
                    marks_awarded=question_result.total_marks,
                    ai_marks=question_result.total_marks,
                    manual_override=False,
                    explanation="",  # Will be set separately
                    key_point_scores=[kp.to_dict() for kp in question_result.key_point_scores]
                )
                
                self.db.add(question_eval)
            
            self.db.commit()
            
            logger.info(f"Saved evaluation results for answer sheet {evaluation_data.answer_sheet_id}")
            return evaluation.id
            
        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"Database error saving evaluation results: {str(e)}")
            raise
    
    def get_evaluation_by_id(self, evaluation_id: str) -> Optional[Dict]:
        """
        Retrieve evaluation results by ID
        
        Args:
            evaluation_id: Unique identifier for the evaluation
            
        Returns:
            Dictionary containing evaluation data or None if not found
        """
        try:
            evaluation = self.db.query(Evaluation).options(
                joinedload(Evaluation.answer_sheet),
                joinedload(Evaluation.rubric),
                joinedload(Evaluation.question_evaluations).joinedload(QuestionEvaluation.question)
            ).filter(Evaluation.id == evaluation_id).first()
            
            if not evaluation:
                logger.warning(f"Evaluation {evaluation_id} not found")
                return None
            
            # Convert to dictionary
            result = {
                "id": evaluation.id,
                "answer_sheet_id": evaluation.answer_sheet_id,
                "student_id": evaluation.answer_sheet.student_id,
                "rubric_id": evaluation.rubric_id,
                "rubric_name": evaluation.rubric.name,
                "total_marks": evaluation.total_marks,
                "max_marks": evaluation.max_marks,
                "created_at": evaluation.created_at.isoformat() if evaluation.created_at else None,
                "updated_at": evaluation.updated_at.isoformat() if evaluation.updated_at else None,
                "question_evaluations": []
            }
            
            # Add question evaluations
            for qe in evaluation.question_evaluations:
                question_data = {
                    "id": qe.id,
                    "question_id": qe.question_id,
                    "question_number": qe.question.question_number if qe.question else None,
                    "question_text": qe.question.question_text if qe.question else None,
                    "student_answer": qe.student_answer,
                    "marks_awarded": qe.marks_awarded,
                    "ai_marks": qe.ai_marks,
                    "manual_override": qe.manual_override,
                    "explanation": qe.explanation,
                    "key_point_scores": qe.key_point_scores,
                    "max_marks": qe.question.max_marks if qe.question else None
                }
                result["question_evaluations"].append(question_data)
            
            return result
            
        except SQLAlchemyError as e:
            logger.error(f"Database error retrieving evaluation {evaluation_id}: {str(e)}")
            raise
    
    def get_evaluations_by_answer_sheet(self, answer_sheet_id: str) -> List[Dict]:
        """
        Retrieve all evaluations for a specific answer sheet
        
        Args:
            answer_sheet_id: Unique identifier for the answer sheet
            
        Returns:
            List of evaluation dictionaries
        """
        try:
            evaluations = self.db.query(Evaluation).options(
                joinedload(Evaluation.rubric),
                joinedload(Evaluation.question_evaluations)
            ).filter(Evaluation.answer_sheet_id == answer_sheet_id).all()
            
            results = []
            for evaluation in evaluations:
                result = {
                    "id": evaluation.id,
                    "rubric_id": evaluation.rubric_id,
                    "rubric_name": evaluation.rubric.name if evaluation.rubric else None,
                    "total_marks": evaluation.total_marks,
                    "max_marks": evaluation.max_marks,
                    "created_at": evaluation.created_at.isoformat() if evaluation.created_at else None
                }
                results.append(result)
            
            return results
            
        except SQLAlchemyError as e:
            logger.error(f"Database error retrieving evaluations for answer sheet {answer_sheet_id}: {str(e)}")
            raise
    
    def get_all_evaluations(self, skip: int = 0, limit: int = 100, 
                           student_id: Optional[str] = None) -> List[Dict]:
        """
        Retrieve all evaluations with optional filtering
        
        Args:
            skip: Number of records to skip (pagination)
            limit: Maximum number of records to return
            student_id: Optional filter by student ID
            
        Returns:
            List of evaluation summary dictionaries
        """
        try:
            query = self.db.query(Evaluation).options(
                joinedload(Evaluation.answer_sheet),
                joinedload(Evaluation.rubric)
            )
            
            # Filter by student ID if provided
            if student_id:
                query = query.join(AnswerSheet).filter(AnswerSheet.student_id == student_id)
            
            evaluations = query.offset(skip).limit(limit).all()
            
            results = []
            for evaluation in evaluations:
                result = {
                    "id": str(evaluation.id),
                    "answer_sheet_id": str(evaluation.answer_sheet_id),
                    "student_id": evaluation.answer_sheet.student_id if evaluation.answer_sheet else None,
                    "rubric_id": str(evaluation.rubric_id),
                    "rubric_name": evaluation.rubric.name if evaluation.rubric else None,
                    "total_marks": evaluation.total_marks,
                    "max_marks": evaluation.max_marks,
                    "evaluation_time": evaluation.created_at.isoformat() if evaluation.created_at else None
                }
                results.append(result)
            
            return results
            
        except SQLAlchemyError as e:
            logger.error(f"Database error retrieving all evaluations: {str(e)}")
            raise
    
    def apply_manual_override(self, question_evaluation_id: str, 
                            new_marks: int, explanation: Optional[str] = None) -> bool:
        """
        Apply manual override to a question evaluation
        
        Args:
            question_evaluation_id: Unique identifier for the question evaluation
            new_marks: New marks to assign
            explanation: Optional explanation for the override
            
        Returns:
            True if successful, False otherwise
            
        Raises:
            ValueError: If question evaluation not found or marks invalid
            SQLAlchemyError: If database operation fails
        """
        try:
            question_eval = self.db.query(QuestionEvaluation).filter(
                QuestionEvaluation.id == question_evaluation_id
            ).first()
            
            if not question_eval:
                raise ValueError(f"Question evaluation {question_evaluation_id} not found")
            
            # Get question to validate marks
            question = self.db.query(Question).filter(
                Question.id == question_eval.question_id
            ).first()
            
            if question and new_marks > question.max_marks:
                raise ValueError(f"Marks {new_marks} exceed maximum {question.max_marks}")
            
            if new_marks < 0:
                raise ValueError(f"Marks cannot be negative")
            
            # Store original AI marks if not already overridden
            if not question_eval.manual_override:
                question_eval.ai_marks = question_eval.marks_awarded
            
            # Apply override
            question_eval.marks_awarded = new_marks
            question_eval.manual_override = True
            
            if explanation:
                question_eval.explanation = explanation
            
            # Flush to ensure the question_eval update is visible
            self.db.flush()
            
            # Update evaluation total
            evaluation = self.db.query(Evaluation).filter(
                Evaluation.id == question_eval.evaluation_id
            ).first()
            
            if evaluation:
                # Recalculate total marks
                total = self.db.query(QuestionEvaluation).filter(
                    QuestionEvaluation.evaluation_id == evaluation.id
                ).with_entities(QuestionEvaluation.marks_awarded).all()
                
                evaluation.total_marks = sum(marks[0] for marks in total)
                self.db.flush()  # Flush to ensure update is visible
            
            self.db.commit()
            
            logger.info(f"Applied manual override to question evaluation {question_evaluation_id}: {new_marks} marks")
            return True
            
        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"Database error applying manual override: {str(e)}")
            raise
    
    def save_processing_data(self, answer_sheet_id: str, 
                           ocr_text: str, segmented_answers: Dict[int, str]) -> bool:
        """
        Save OCR and segmentation processing data
        
        Args:
            answer_sheet_id: Unique identifier for the answer sheet
            ocr_text: Extracted OCR text
            segmented_answers: Dictionary mapping question numbers to answers
            
        Returns:
            True if successful, False otherwise
            
        Raises:
            ValueError: If answer sheet not found
            SQLAlchemyError: If database operation fails
        """
        try:
            answer_sheet = self.db.query(AnswerSheet).filter(
                AnswerSheet.id == answer_sheet_id
            ).first()
            
            if not answer_sheet:
                raise ValueError(f"Answer sheet {answer_sheet_id} not found")
            
            # For now, we'll store this data in the file system
            # In a production system, you might want a separate table for processing data
            import json
            import os
            
            # Create processing data directory
            processing_dir = os.path.join(
                os.path.dirname(answer_sheet.file_path),
                "processed"
            )
            os.makedirs(processing_dir, exist_ok=True)
            
            # Save OCR text
            ocr_file = os.path.join(processing_dir, "ocr_result.json")
            with open(ocr_file, 'w', encoding='utf-8') as f:
                json.dump({"text": ocr_text}, f, ensure_ascii=False, indent=2)
            
            # Save segmented answers
            segmented_file = os.path.join(processing_dir, "segmented_answers.json")
            with open(segmented_file, 'w', encoding='utf-8') as f:
                json.dump(segmented_answers, f, ensure_ascii=False, indent=2)
            
            logger.info(f"Saved processing data for answer sheet {answer_sheet_id}")
            return True
            
        except (ValueError, OSError) as e:
            logger.error(f"Error saving processing data: {str(e)}")
            raise
    
    def get_processing_data(self, answer_sheet_id: str) -> Optional[Dict]:
        """
        Retrieve OCR and segmentation processing data
        
        Args:
            answer_sheet_id: Unique identifier for the answer sheet
            
        Returns:
            Dictionary containing OCR text and segmented answers, or None if not found
        """
        try:
            answer_sheet = self.db.query(AnswerSheet).filter(
                AnswerSheet.id == answer_sheet_id
            ).first()
            
            if not answer_sheet:
                logger.warning(f"Answer sheet {answer_sheet_id} not found")
                return None
            
            import json
            import os
            
            processing_dir = os.path.join(
                os.path.dirname(answer_sheet.file_path),
                "processed"
            )
            
            result = {}
            
            # Load OCR text
            ocr_file = os.path.join(processing_dir, "ocr_result.json")
            if os.path.exists(ocr_file):
                with open(ocr_file, 'r', encoding='utf-8') as f:
                    ocr_data = json.load(f)
                    result["ocr_text"] = ocr_data.get("text", "")
            
            # Load segmented answers
            segmented_file = os.path.join(processing_dir, "segmented_answers.json")
            if os.path.exists(segmented_file):
                with open(segmented_file, 'r', encoding='utf-8') as f:
                    result["segmented_answers"] = json.load(f)
            
            return result if result else None
            
        except (OSError, json.JSONDecodeError) as e:
            logger.error(f"Error loading processing data: {str(e)}")
            return None


def get_results_service(db: Session) -> ResultsService:
    """
    Factory function to create a ResultsService instance
    
    Args:
        db: SQLAlchemy database session
        
    Returns:
        ResultsService instance
    """
    return ResultsService(db)
