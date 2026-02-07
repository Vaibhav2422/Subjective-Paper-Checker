"""
Property test for data consistency validation
Feature: ai-answer-evaluation, Property 23: Data Consistency Validation
"""
import pytest
from hypothesis import given, strategies as st, settings, HealthCheck, assume
from sqlalchemy.orm import Session
import tempfile
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models.rubric import Rubric, Question, KeyPoint
from app.models.answer_sheet import AnswerSheet, ProcessingStatus
from app.models.evaluation import Evaluation, QuestionEvaluation
from app.services.data_validation_service import DataValidationService
from app.core.database import Base


# Hypothesis strategies for generating test data
import uuid

@st.composite
def valid_rubric_data(draw):
    """Generate valid rubric data"""
    rubric_id = str(uuid.uuid4())
    rubric_name = draw(st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd', 'Zs'))))
    
    return {
        "id": rubric_id,
        "name": rubric_name
    }


@st.composite
def valid_question_data(draw, rubric_id: str):
    """Generate valid question data"""
    question_id = str(uuid.uuid4())
    question_number = draw(st.integers(min_value=1, max_value=100))
    question_text = draw(st.text(min_size=1, max_size=200, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd', 'Zs', 'Po'))))
    max_marks = draw(st.integers(min_value=5, max_value=50))
    
    return {
        "id": question_id,
        "rubric_id": rubric_id,
        "question_number": question_number,
        "question_text": question_text,
        "max_marks": max_marks,
        "model_answer": "Sample model answer"
    }


@st.composite
def valid_keypoint_data(draw, question_id: str, max_marks: int):
    """Generate valid key point data that doesn't exceed max marks"""
    keypoint_id = str(uuid.uuid4())
    description = draw(st.text(min_size=1, max_size=100, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd', 'Zs'))))
    # Ensure marks don't exceed max_marks
    marks = draw(st.integers(min_value=1, max_value=min(max_marks, 10)))
    
    return {
        "id": keypoint_id,
        "question_id": question_id,
        "description": description,
        "marks": marks,
        "keywords": ["keyword1", "keyword2"]
    }


@st.composite
def valid_answer_sheet_data(draw):
    """Generate valid answer sheet data"""
    sheet_id = str(uuid.uuid4())
    student_id = draw(st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'))))
    file_path = draw(st.text(min_size=5, max_size=100, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd', 'Pd', 'Pc'))))
    
    return {
        "id": sheet_id,
        "student_id": student_id,
        "file_path": file_path,
        "original_filename": "test.pdf",
        "file_size": 1024,
        "mime_type": "application/pdf",
        "status": ProcessingStatus.COMPLETED
    }


@st.composite
def valid_evaluation_data(draw, answer_sheet_id: str, rubric_id: str):
    """Generate valid evaluation data"""
    eval_id = str(uuid.uuid4())
    total_marks = draw(st.integers(min_value=0, max_value=100))
    max_marks = draw(st.integers(min_value=total_marks, max_value=100))
    
    return {
        "id": eval_id,
        "answer_sheet_id": answer_sheet_id,
        "rubric_id": rubric_id,
        "total_marks": total_marks,
        "max_marks": max_marks
    }


@st.composite
def valid_question_evaluation_data(draw, evaluation_id: str, question_id: str, max_marks: int, question_number: int = 1):
    """Generate valid question evaluation data"""
    qe_id = str(uuid.uuid4())
    marks_awarded = draw(st.integers(min_value=0, max_value=max_marks))
    ai_marks = draw(st.integers(min_value=0, max_value=max_marks))
    manual_override = marks_awarded != ai_marks
    
    return {
        "id": qe_id,
        "evaluation_id": evaluation_id,
        "question_id": question_id,
        "question_number": question_number,
        "student_answer": "Sample student answer",
        "marks_awarded": marks_awarded,
        "ai_marks": ai_marks,
        "manual_override": manual_override,
        "explanation": "Sample explanation",
        "key_point_scores": []
    }


class TestDataConsistencyValidation:
    """Test data consistency validation property"""
    
    @given(
        st.data()
    )
    @settings(suppress_health_check=[HealthCheck.function_scoped_fixture], max_examples=100, deadline=None)
    def test_data_consistency_validation_property(self, data):
        """
        Property 23: Data Consistency Validation
        For any stored data, the system should maintain referential integrity between 
        related entities (rubrics-questions-keypoints, answer sheets-evaluations-results) 
        and prevent data corruption.
        Validates: Requirements 8.5
        """
        # Create temporary database for this test
        db_fd, db_path = tempfile.mkstemp(suffix='.db')
        os.close(db_fd)
        
        try:
            # Create engine and session
            engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
            TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
            
            # Create tables
            Base.metadata.create_all(bind=engine)
            
            # Create session
            db_session = TestingSessionLocal()
            
            try:
                # Create validation service
                validation_service = DataValidationService(db_session)
                
                # Generate and create valid rubric structure
                rubric_data = data.draw(valid_rubric_data())
                rubric = Rubric(**rubric_data)
                db_session.add(rubric)
                db_session.flush()
                
                # Generate and create questions
                num_questions = data.draw(st.integers(min_value=1, max_value=3))
                questions = []
                for _ in range(num_questions):
                    question_data = data.draw(valid_question_data(rubric.id))
                    question = Question(**question_data)
                    db_session.add(question)
                    db_session.flush()
                    questions.append(question)
                    
                    # Generate and create key points for each question
                    num_keypoints = data.draw(st.integers(min_value=1, max_value=3))
                    total_kp_marks = 0
                    for _ in range(num_keypoints):
                        # Ensure total key point marks don't exceed question max marks
                        remaining_marks = question.max_marks - total_kp_marks
                        if remaining_marks <= 0:
                            break
                        
                        keypoint_data = data.draw(valid_keypoint_data(question.id, remaining_marks))
                        keypoint = KeyPoint(**keypoint_data)
                        db_session.add(keypoint)
                        total_kp_marks += keypoint.marks
                
                db_session.flush()
                
                # Generate and create answer sheet
                answer_sheet_data = data.draw(valid_answer_sheet_data())
                answer_sheet = AnswerSheet(**answer_sheet_data)
                db_session.add(answer_sheet)
                db_session.flush()
                
                # Generate and create evaluation
                evaluation_data = data.draw(valid_evaluation_data(answer_sheet.id, rubric.id))
                evaluation = Evaluation(**evaluation_data)
                db_session.add(evaluation)
                db_session.flush()
                
                # Generate and create question evaluations
                total_marks = 0
                for question in questions:
                    qe_data = data.draw(valid_question_evaluation_data(
                        evaluation.id, 
                        question.id, 
                        question.max_marks,
                        question.question_number
                    ))
                    question_eval = QuestionEvaluation(**qe_data)
                    db_session.add(question_eval)
                    total_marks += question_eval.marks_awarded
                
                # Update evaluation total marks to match sum of question evaluations
                evaluation.total_marks = total_marks
                
                db_session.commit()
                
                # Property 1: Validate rubric integrity
                is_valid, errors = validation_service.validate_rubric_integrity(rubric.id)
                assert is_valid, f"Rubric integrity validation failed: {errors}"
                
                # Property 2: Validate answer sheet integrity
                is_valid, errors = validation_service.validate_answer_sheet_integrity(answer_sheet.id)
                assert is_valid, f"Answer sheet integrity validation failed: {errors}"
                
                # Property 3: Validate evaluation integrity
                is_valid, errors = validation_service.validate_evaluation_integrity(evaluation.id)
                assert is_valid, f"Evaluation integrity validation failed: {errors}"
                
                # Property 4: Validate overall data consistency
                is_valid, all_errors = validation_service.validate_data_consistency()
                assert is_valid, f"Data consistency validation failed: {all_errors}"
                
                # Property 5: Verify no orphaned records exist
                assert len(all_errors["orphaned_records"]) == 0, \
                    f"Found orphaned records: {all_errors['orphaned_records']}"
                
                # Property 6: Verify referential integrity - all foreign keys are valid
                # Check questions reference valid rubric
                for question in questions:
                    assert question.rubric_id == rubric.id, \
                        "Question should reference the correct rubric"
                
                # Check key points reference valid questions
                all_keypoints = db_session.query(KeyPoint).all()
                question_ids = {q.id for q in questions}
                for kp in all_keypoints:
                    assert kp.question_id in question_ids, \
                        "Key point should reference a valid question"
                
                # Check evaluation references valid entities
                assert evaluation.answer_sheet_id == answer_sheet.id, \
                    "Evaluation should reference the correct answer sheet"
                assert evaluation.rubric_id == rubric.id, \
                    "Evaluation should reference the correct rubric"
                
                # Check question evaluations reference valid entities
                all_qe = db_session.query(QuestionEvaluation).all()
                for qe in all_qe:
                    assert qe.evaluation_id == evaluation.id, \
                        "Question evaluation should reference the correct evaluation"
                    assert qe.question_id in question_ids, \
                        "Question evaluation should reference a valid question"
                
                # Property 7: Verify marks consistency
                calculated_total = sum(qe.marks_awarded for qe in all_qe)
                assert evaluation.total_marks == calculated_total, \
                    f"Evaluation total marks ({evaluation.total_marks}) should match " \
                    f"sum of question marks ({calculated_total})"
                
                # Property 8: Verify manual override consistency
                for qe in all_qe:
                    if qe.manual_override:
                        assert qe.marks_awarded != qe.ai_marks, \
                            "Manual override should mean marks differ from AI marks"
                
                # Property 9: Test corruption prevention
                can_delete, reason = validation_service.prevent_data_corruption("rubric", rubric.id)
                assert not can_delete, \
                    "Should not be able to delete rubric with dependent evaluations"
                assert "evaluations depend on it" in reason, \
                    "Reason should mention dependent evaluations"
                
                can_delete, reason = validation_service.prevent_data_corruption("answer_sheet", answer_sheet.id)
                assert not can_delete, \
                    "Should not be able to delete answer sheet with dependent evaluations"
                
            finally:
                db_session.close()
                
        finally:
            # Cleanup
            try:
                os.unlink(db_path)
            except (OSError, PermissionError):
                pass  # Ignore cleanup errors
    
    @given(st.data())
    @settings(suppress_health_check=[HealthCheck.function_scoped_fixture], max_examples=100, deadline=None)
    def test_orphaned_records_detection(self, data):
        """
        Test that the system can detect orphaned records with invalid foreign keys
        """
        # Create temporary database for this test
        db_fd, db_path = tempfile.mkstemp(suffix='.db')
        os.close(db_fd)
        
        try:
            # Create engine and session
            engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
            TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
            
            # Create tables
            Base.metadata.create_all(bind=engine)
            
            # Create session
            db_session = TestingSessionLocal()
            
            try:
                # Create validation service
                validation_service = DataValidationService(db_session)
                
                # Create a question with an invalid rubric_id (orphaned)
                invalid_rubric_id = str(uuid.uuid4())
                question_data = data.draw(valid_question_data(invalid_rubric_id))
                question = Question(**question_data)
                db_session.add(question)
                db_session.commit()
                
                # Validate data consistency - should detect orphaned question
                is_valid, all_errors = validation_service.validate_data_consistency()
                
                # Should not be valid due to orphaned record
                assert not is_valid, "Should detect orphaned records"
                
                # Should have orphaned record errors
                assert len(all_errors["orphaned_records"]) > 0, \
                    "Should report orphaned records"
                
                # Error message should mention orphaned questions
                orphaned_errors = " ".join(all_errors["orphaned_records"])
                assert "orphaned questions" in orphaned_errors.lower(), \
                    "Should specifically mention orphaned questions"
                
            finally:
                db_session.close()
                
        finally:
            # Cleanup
            try:
                os.unlink(db_path)
            except (OSError, PermissionError):
                pass  # Ignore cleanup errors
    
    @given(st.data())
    @settings(suppress_health_check=[HealthCheck.function_scoped_fixture], max_examples=100, deadline=None)
    def test_marks_validation(self, data):
        """
        Test that the system validates marks don't exceed maximum allowed
        """
        # Create temporary database for this test
        db_fd, db_path = tempfile.mkstemp(suffix='.db')
        os.close(db_fd)
        
        try:
            # Create engine and session
            engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
            TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
            
            # Create tables
            Base.metadata.create_all(bind=engine)
            
            # Create session
            db_session = TestingSessionLocal()
            
            try:
                # Create validation service
                validation_service = DataValidationService(db_session)
                
                # Create valid rubric and question
                rubric_data = data.draw(valid_rubric_data())
                rubric = Rubric(**rubric_data)
                db_session.add(rubric)
                db_session.flush()
                
                question_data = data.draw(valid_question_data(rubric.id))
                question = Question(**question_data)
                db_session.add(question)
                db_session.flush()
                
                # Create key points that exceed max marks
                max_marks = question.max_marks
                excess_marks = data.draw(st.integers(min_value=1, max_value=20))
                
                keypoint1_data = data.draw(valid_keypoint_data(question.id, max_marks))
                keypoint1 = KeyPoint(**keypoint1_data)
                keypoint1.marks = max_marks  # Use all marks
                db_session.add(keypoint1)
                
                keypoint2_data = data.draw(valid_keypoint_data(question.id, max_marks))
                keypoint2 = KeyPoint(**keypoint2_data)
                keypoint2.marks = excess_marks  # This will cause total to exceed
                db_session.add(keypoint2)
                
                db_session.commit()
                
                # Validate rubric integrity - should detect marks exceeding max
                is_valid, errors = validation_service.validate_rubric_integrity(rubric.id)
                
                # Should not be valid
                assert not is_valid, "Should detect marks exceeding maximum"
                
                # Should have error about exceeding marks
                errors_text = " ".join(errors)
                assert "exceeds max marks" in errors_text.lower(), \
                    "Should report marks exceeding maximum"
                
            finally:
                db_session.close()
                
        finally:
            # Cleanup
            try:
                os.unlink(db_path)
            except (OSError, PermissionError):
                pass  # Ignore cleanup errors
