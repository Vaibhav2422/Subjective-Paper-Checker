"""
Data validation service for ensuring data integrity and consistency
"""
from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_

from app.models.rubric import Rubric, Question, KeyPoint
from app.models.answer_sheet import AnswerSheet
from app.models.evaluation import Evaluation, QuestionEvaluation


class DataValidationError(Exception):
    """Custom exception for data validation errors"""
    pass


class DataValidationService:
    """Service for comprehensive data validation and integrity checks"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def validate_rubric_integrity(self, rubric_id: str) -> Tuple[bool, List[str]]:
        """
        Validate referential integrity for a rubric and its related entities
        
        Args:
            rubric_id: The rubric ID to validate
            
        Returns:
            Tuple of (is_valid, list of error messages)
        """
        errors = []
        
        # Check if rubric exists
        rubric = self.db.query(Rubric).filter(Rubric.id == rubric_id).first()
        if not rubric:
            errors.append(f"Rubric with ID {rubric_id} does not exist")
            return False, errors
        
        # Check if rubric has questions
        questions = self.db.query(Question).filter(Question.rubric_id == rubric_id).all()
        if not questions:
            errors.append(f"Rubric {rubric_id} has no questions")
        
        # Validate each question
        for question in questions:
            question_errors = self._validate_question_integrity(question)
            errors.extend(question_errors)
        
        return len(errors) == 0, errors
    
    def _validate_question_integrity(self, question: Question) -> List[str]:
        """
        Validate integrity of a single question
        
        Args:
            question: The question to validate
            
        Returns:
            List of error messages
        """
        errors = []
        
        # Check if question has key points
        key_points = self.db.query(KeyPoint).filter(KeyPoint.question_id == question.id).all()
        if not key_points:
            errors.append(f"Question {question.id} has no key points")
            return errors
        
        # Validate marks allocation
        total_key_point_marks = sum(kp.marks for kp in key_points)
        if total_key_point_marks > question.max_marks:
            errors.append(
                f"Question {question.id}: Total key point marks ({total_key_point_marks}) "
                f"exceeds max marks ({question.max_marks})"
            )
        
        # Validate individual key points
        for kp in key_points:
            if kp.marks < 0:
                errors.append(f"KeyPoint {kp.id}: Marks cannot be negative ({kp.marks})")
            if not kp.description or kp.description.strip() == "":
                errors.append(f"KeyPoint {kp.id}: Description cannot be empty")
        
        return errors
    
    def validate_answer_sheet_integrity(self, answer_sheet_id: str) -> Tuple[bool, List[str]]:
        """
        Validate referential integrity for an answer sheet
        
        Args:
            answer_sheet_id: The answer sheet ID to validate
            
        Returns:
            Tuple of (is_valid, list of error messages)
        """
        errors = []
        
        # Check if answer sheet exists
        answer_sheet = self.db.query(AnswerSheet).filter(
            AnswerSheet.id == answer_sheet_id
        ).first()
        if not answer_sheet:
            errors.append(f"AnswerSheet with ID {answer_sheet_id} does not exist")
            return False, errors
        
        # Validate student ID
        if not answer_sheet.student_id or answer_sheet.student_id.strip() == "":
            errors.append(f"AnswerSheet {answer_sheet_id}: Student ID cannot be empty")
        
        # Validate file path
        if not answer_sheet.file_path or answer_sheet.file_path.strip() == "":
            errors.append(f"AnswerSheet {answer_sheet_id}: File path cannot be empty")
        
        return len(errors) == 0, errors
    
    def validate_evaluation_integrity(self, evaluation_id: str) -> Tuple[bool, List[str]]:
        """
        Validate referential integrity for an evaluation
        
        Args:
            evaluation_id: The evaluation ID to validate
            
        Returns:
            Tuple of (is_valid, list of error messages)
        """
        errors = []
        
        # Check if evaluation exists
        evaluation = self.db.query(Evaluation).filter(
            Evaluation.id == evaluation_id
        ).first()
        if not evaluation:
            errors.append(f"Evaluation with ID {evaluation_id} does not exist")
            return False, errors
        
        # Validate foreign key references
        answer_sheet = self.db.query(AnswerSheet).filter(
            AnswerSheet.id == evaluation.answer_sheet_id
        ).first()
        if not answer_sheet:
            errors.append(
                f"Evaluation {evaluation_id}: Referenced answer sheet "
                f"{evaluation.answer_sheet_id} does not exist"
            )
        
        rubric = self.db.query(Rubric).filter(
            Rubric.id == evaluation.rubric_id
        ).first()
        if not rubric:
            errors.append(
                f"Evaluation {evaluation_id}: Referenced rubric "
                f"{evaluation.rubric_id} does not exist"
            )
        
        # Validate question evaluations
        question_evaluations = self.db.query(QuestionEvaluation).filter(
            QuestionEvaluation.evaluation_id == evaluation_id
        ).all()
        
        for qe in question_evaluations:
            qe_errors = self._validate_question_evaluation_integrity(qe, evaluation)
            errors.extend(qe_errors)
        
        # Validate total marks calculation
        calculated_total = sum(qe.marks_awarded for qe in question_evaluations)
        if calculated_total != evaluation.total_marks:
            errors.append(
                f"Evaluation {evaluation_id}: Total marks mismatch. "
                f"Stored: {evaluation.total_marks}, Calculated: {calculated_total}"
            )
        
        return len(errors) == 0, errors
    
    def _validate_question_evaluation_integrity(
        self, 
        question_eval: QuestionEvaluation,
        evaluation: Evaluation
    ) -> List[str]:
        """
        Validate integrity of a single question evaluation
        
        Args:
            question_eval: The question evaluation to validate
            evaluation: The parent evaluation
            
        Returns:
            List of error messages
        """
        errors = []
        
        # Validate question reference
        question = self.db.query(Question).filter(
            Question.id == question_eval.question_id
        ).first()
        if not question:
            errors.append(
                f"QuestionEvaluation {question_eval.id}: Referenced question "
                f"{question_eval.question_id} does not exist"
            )
            return errors
        
        # Validate question belongs to evaluation's rubric
        if question.rubric_id != evaluation.rubric_id:
            errors.append(
                f"QuestionEvaluation {question_eval.id}: Question {question.id} "
                f"does not belong to rubric {evaluation.rubric_id}"
            )
        
        # Validate marks
        if question_eval.marks_awarded < 0:
            errors.append(
                f"QuestionEvaluation {question_eval.id}: Marks awarded cannot be negative"
            )
        
        if question_eval.marks_awarded > question.max_marks:
            errors.append(
                f"QuestionEvaluation {question_eval.id}: Marks awarded "
                f"({question_eval.marks_awarded}) exceeds max marks ({question.max_marks})"
            )
        
        if question_eval.ai_marks < 0:
            errors.append(
                f"QuestionEvaluation {question_eval.id}: AI marks cannot be negative"
            )
        
        # Validate manual override consistency
        if question_eval.manual_override:
            if question_eval.marks_awarded == question_eval.ai_marks:
                errors.append(
                    f"QuestionEvaluation {question_eval.id}: Manual override flag is set "
                    f"but marks_awarded equals ai_marks"
                )
        
        return errors
    
    def validate_data_consistency(self) -> Tuple[bool, Dict[str, List[str]]]:
        """
        Perform comprehensive data consistency validation across all models
        
        Returns:
            Tuple of (is_valid, dictionary of entity types to error lists)
        """
        all_errors = {
            "rubrics": [],
            "answer_sheets": [],
            "evaluations": [],
            "orphaned_records": []
        }
        
        # Validate all rubrics
        rubrics = self.db.query(Rubric).all()
        for rubric in rubrics:
            is_valid, errors = self.validate_rubric_integrity(rubric.id)
            if not is_valid:
                all_errors["rubrics"].extend(errors)
        
        # Validate all answer sheets
        answer_sheets = self.db.query(AnswerSheet).all()
        for answer_sheet in answer_sheets:
            is_valid, errors = self.validate_answer_sheet_integrity(answer_sheet.id)
            if not is_valid:
                all_errors["answer_sheets"].extend(errors)
        
        # Validate all evaluations
        evaluations = self.db.query(Evaluation).all()
        for evaluation in evaluations:
            is_valid, errors = self.validate_evaluation_integrity(evaluation.id)
            if not is_valid:
                all_errors["evaluations"].extend(errors)
        
        # Check for orphaned records
        orphaned_errors = self._check_orphaned_records()
        all_errors["orphaned_records"].extend(orphaned_errors)
        
        # Check if any errors exist
        has_errors = any(len(errors) > 0 for errors in all_errors.values())
        
        return not has_errors, all_errors
    
    def _check_orphaned_records(self) -> List[str]:
        """
        Check for orphaned records (records with invalid foreign keys)
        
        Returns:
            List of error messages for orphaned records
        """
        errors = []
        
        # Check for questions without valid rubric
        orphaned_questions = self.db.query(Question).filter(
            ~Question.rubric_id.in_(
                self.db.query(Rubric.id)
            )
        ).all()
        if orphaned_questions:
            errors.append(
                f"Found {len(orphaned_questions)} orphaned questions without valid rubric"
            )
        
        # Check for key points without valid question
        orphaned_keypoints = self.db.query(KeyPoint).filter(
            ~KeyPoint.question_id.in_(
                self.db.query(Question.id)
            )
        ).all()
        if orphaned_keypoints:
            errors.append(
                f"Found {len(orphaned_keypoints)} orphaned key points without valid question"
            )
        
        # Check for evaluations without valid answer sheet
        orphaned_evaluations_as = self.db.query(Evaluation).filter(
            ~Evaluation.answer_sheet_id.in_(
                self.db.query(AnswerSheet.id)
            )
        ).all()
        if orphaned_evaluations_as:
            errors.append(
                f"Found {len(orphaned_evaluations_as)} evaluations without valid answer sheet"
            )
        
        # Check for evaluations without valid rubric
        orphaned_evaluations_r = self.db.query(Evaluation).filter(
            ~Evaluation.rubric_id.in_(
                self.db.query(Rubric.id)
            )
        ).all()
        if orphaned_evaluations_r:
            errors.append(
                f"Found {len(orphaned_evaluations_r)} evaluations without valid rubric"
            )
        
        # Check for question evaluations without valid evaluation
        orphaned_qe = self.db.query(QuestionEvaluation).filter(
            ~QuestionEvaluation.evaluation_id.in_(
                self.db.query(Evaluation.id)
            )
        ).all()
        if orphaned_qe:
            errors.append(
                f"Found {len(orphaned_qe)} question evaluations without valid evaluation"
            )
        
        # Check for question evaluations without valid question
        orphaned_qe_q = self.db.query(QuestionEvaluation).filter(
            ~QuestionEvaluation.question_id.in_(
                self.db.query(Question.id)
            )
        ).all()
        if orphaned_qe_q:
            errors.append(
                f"Found {len(orphaned_qe_q)} question evaluations without valid question"
            )
        
        return errors
    
    def prevent_data_corruption(self, entity_type: str, entity_id: str) -> Tuple[bool, str]:
        """
        Check if deleting an entity would cause data corruption
        
        Args:
            entity_type: Type of entity ('rubric', 'answer_sheet', 'evaluation', etc.)
            entity_id: ID of the entity to check
            
        Returns:
            Tuple of (can_delete, reason message)
        """
        if entity_type == "rubric":
            # Check if rubric is used in any evaluations
            evaluations = self.db.query(Evaluation).filter(
                Evaluation.rubric_id == entity_id
            ).count()
            if evaluations > 0:
                return False, f"Cannot delete rubric: {evaluations} evaluations depend on it"
            return True, "Safe to delete"
        
        elif entity_type == "answer_sheet":
            # Check if answer sheet has evaluations
            evaluations = self.db.query(Evaluation).filter(
                Evaluation.answer_sheet_id == entity_id
            ).count()
            if evaluations > 0:
                return False, f"Cannot delete answer sheet: {evaluations} evaluations depend on it"
            return True, "Safe to delete"
        
        elif entity_type == "question":
            # Check if question is used in any question evaluations
            question_evals = self.db.query(QuestionEvaluation).filter(
                QuestionEvaluation.question_id == entity_id
            ).count()
            if question_evals > 0:
                return False, f"Cannot delete question: {question_evals} evaluations depend on it"
            return True, "Safe to delete"
        
        else:
            return True, "Unknown entity type, assuming safe to delete"
