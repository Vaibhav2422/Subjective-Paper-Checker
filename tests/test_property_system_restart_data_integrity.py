"""
Property-based test for System Restart Data Integrity
Feature: ai-answer-evaluation, Property 22: System Restart Data Integrity
**Validates: Requirements 8.4**
"""
import pytest
import tempfile
import os
from pathlib import Path
from hypothesis import given, strategies as st, settings as hypothesis_settings
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.models.rubric import Rubric, Question, KeyPoint
from app.models.answer_sheet import AnswerSheet, ProcessingStatus
from app.models.evaluation import Evaluation, QuestionEvaluation
from app.services.rubric_service import RubricService
from app.services.answer_sheet_service import AnswerSheetService
from app.schemas.rubric import RubricCreate, QuestionCreate, KeyPointCreate


# Hypothesis strategies for generating test data
@st.composite
def rubric_data_strategy(draw):
    """Generate valid rubric data"""
    name = draw(st.text(min_size=1, max_size=100, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd', 'Pc', 'Pd', 'Zs'))))
    
    # Generate 1-3 questions
    num_questions = draw(st.integers(min_value=1, max_value=3))
    questions = []
    
    for i in range(num_questions):
        question_number = i + 1
        question_text = draw(st.text(min_size=10, max_size=200, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd', 'Pc', 'Pd', 'Zs', 'Po'))))
        max_marks = draw(st.integers(min_value=1, max_value=20))
        model_answer = draw(st.text(min_size=5, max_size=500, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd', 'Pc', 'Pd', 'Zs', 'Po'))))
        
        # Generate 1-3 key points that don't exceed max_marks
        num_key_points = draw(st.integers(min_value=1, max_value=min(3, max_marks)))
        key_points = []
        remaining_marks = max_marks
        
        for j in range(num_key_points):
            if j == num_key_points - 1:  # Last key point gets remaining marks
                marks = max(1, remaining_marks)
            else:
                # Ensure we leave at least 1 mark for each remaining key point
                min_marks_needed_for_others = num_key_points - j - 1
                max_possible = max(1, remaining_marks - min_marks_needed_for_others)
                marks = draw(st.integers(min_value=1, max_value=max_possible))
                remaining_marks -= marks
            
            description = draw(st.text(min_size=5, max_size=100, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd', 'Pc', 'Pd', 'Zs'))))
            keywords = draw(st.lists(st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'))), min_size=0, max_size=5))
            
            key_points.append(KeyPointCreate(
                description=description,
                marks=marks,
                keywords=keywords if keywords else None
            ))
        
        questions.append(QuestionCreate(
            question_number=question_number,
            question_text=question_text,
            max_marks=max_marks,
            model_answer=model_answer,
            key_points=key_points
        ))
    
    return RubricCreate(name=name, questions=questions)


@st.composite
def answer_sheet_data_strategy(draw):
    """Generate valid answer sheet data"""
    student_id = draw(st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'))))
    filename = draw(st.text(min_size=1, max_size=100, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd', 'Pc', 'Pd')))) + ".pdf"
    file_size = draw(st.integers(min_value=1, max_value=10000000))  # Up to 10MB
    mime_type = draw(st.sampled_from(["image/jpeg", "image/png", "application/pdf"]))
    
    return {
        "student_id": student_id,
        "filename": filename,
        "file_size": file_size,
        "mime_type": mime_type
    }


class TestSystemRestartDataIntegrity:
    """Test system restart data integrity property"""
    
    def create_temp_database(self):
        """Create a temporary database for testing"""
        db_fd, db_path = tempfile.mkstemp(suffix='.db')
        os.close(db_fd)
        
        engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        
        # Create tables
        Base.metadata.create_all(bind=engine)
        
        return engine, SessionLocal, db_path
    
    @given(rubric_data=rubric_data_strategy())
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_rubric_data_persists_after_restart(self, rubric_data):
        """
        Property 22: System Restart Data Integrity
        For any rubric data stored before a system restart, 
        the rubric should remain accessible and unchanged after the system restarts.
        **Validates: Requirements 8.4**
        """
        # Create first database session (before "restart")
        engine1, SessionLocal1, db_path = self.create_temp_database()
        
        try:
            # Store rubric data in first session
            db1 = SessionLocal1()
            service1 = RubricService(db1)
            
            created_rubric = service1.create_rubric(rubric_data)
            original_rubric_id = created_rubric.id
            original_name = created_rubric.name
            original_questions_count = len(created_rubric.questions)
            
            # Collect original question data
            original_questions = []
            for question in created_rubric.questions:
                original_questions.append({
                    'question_number': question.question_number,
                    'question_text': question.question_text,
                    'max_marks': question.max_marks,
                    'model_answer': question.model_answer,
                    'key_points_count': len(question.key_points)
                })
            
            db1.close()
            engine1.dispose()
            
            # Simulate system restart by creating new engine and session
            engine2 = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
            SessionLocal2 = sessionmaker(autocommit=False, autoflush=False, bind=engine2)
            
            # Retrieve data in second session (after "restart")
            db2 = SessionLocal2()
            service2 = RubricService(db2)
            
            retrieved_rubric = service2.get_rubric(original_rubric_id)
            
            # Verify data integrity after restart
            assert retrieved_rubric is not None, "Rubric should exist after restart"
            assert retrieved_rubric.id == original_rubric_id, "Rubric ID should be unchanged"
            assert retrieved_rubric.name == original_name, "Rubric name should be unchanged"
            assert len(retrieved_rubric.questions) == original_questions_count, "Questions count should be unchanged"
            
            # Verify each question's data integrity
            for i, question in enumerate(retrieved_rubric.questions):
                original_q = original_questions[i]
                assert question.question_number == original_q['question_number'], f"Question {i+1} number should be unchanged"
                assert question.question_text == original_q['question_text'], f"Question {i+1} text should be unchanged"
                assert question.max_marks == original_q['max_marks'], f"Question {i+1} max marks should be unchanged"
                assert question.model_answer == original_q['model_answer'], f"Question {i+1} model answer should be unchanged"
                assert len(question.key_points) == original_q['key_points_count'], f"Question {i+1} key points count should be unchanged"
            
            db2.close()
            engine2.dispose()
            
        finally:
            # Cleanup
            if os.path.exists(db_path):
                os.unlink(db_path)
    
    @given(answer_sheet_data=answer_sheet_data_strategy())
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_answer_sheet_data_persists_after_restart(self, answer_sheet_data):
        """
        Property 22: System Restart Data Integrity (Answer Sheets)
        For any answer sheet data stored before a system restart,
        the answer sheet should remain accessible and unchanged after the system restarts.
        **Validates: Requirements 8.4**
        """
        # Create first database session (before "restart")
        engine1, SessionLocal1, db_path = self.create_temp_database()
        
        try:
            # Create temporary file for answer sheet
            with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as temp_file:
                temp_file.write(b"dummy content")
                temp_file_path = temp_file.name
            
            try:
                # Store answer sheet data in first session
                db1 = SessionLocal1()
                
                answer_sheet = AnswerSheet(
                    student_id=answer_sheet_data["student_id"],
                    file_path=temp_file_path,
                    original_filename=answer_sheet_data["filename"],
                    file_size=answer_sheet_data["file_size"],
                    mime_type=answer_sheet_data["mime_type"],
                    status=ProcessingStatus.UPLOADED
                )
                
                db1.add(answer_sheet)
                db1.commit()
                db1.refresh(answer_sheet)
                
                original_id = answer_sheet.id
                original_student_id = answer_sheet.student_id
                original_filename = answer_sheet.original_filename
                original_file_size = answer_sheet.file_size
                original_mime_type = answer_sheet.mime_type
                original_status = answer_sheet.status
                
                db1.close()
                engine1.dispose()
                
                # Simulate system restart
                engine2 = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
                SessionLocal2 = sessionmaker(autocommit=False, autoflush=False, bind=engine2)
                
                # Retrieve data in second session (after "restart")
                db2 = SessionLocal2()
                retrieved_answer_sheet = db2.query(AnswerSheet).filter(AnswerSheet.id == original_id).first()
                
                # Verify data integrity after restart
                assert retrieved_answer_sheet is not None, "Answer sheet should exist after restart"
                assert retrieved_answer_sheet.id == original_id, "Answer sheet ID should be unchanged"
                assert retrieved_answer_sheet.student_id == original_student_id, "Student ID should be unchanged"
                assert retrieved_answer_sheet.original_filename == original_filename, "Filename should be unchanged"
                assert retrieved_answer_sheet.file_size == original_file_size, "File size should be unchanged"
                assert retrieved_answer_sheet.mime_type == original_mime_type, "MIME type should be unchanged"
                assert retrieved_answer_sheet.status == original_status, "Status should be unchanged"
                
                db2.close()
                engine2.dispose()
                
            finally:
                # Cleanup temp file
                if os.path.exists(temp_file_path):
                    os.unlink(temp_file_path)
                    
        finally:
            # Cleanup database
            if os.path.exists(db_path):
                os.unlink(db_path)
    
    def test_database_connection_after_restart(self):
        """
        Property 22: System Restart Data Integrity (Database Connection)
        For any system restart, the database connection should be re-established
        and all stored data should remain accessible.
        **Validates: Requirements 8.4**
        """
        # Create database and add some data
        engine1, SessionLocal1, db_path = self.create_temp_database()
        
        try:
            db1 = SessionLocal1()
            
            # Create a simple rubric
            rubric = Rubric(name="Test Rubric")
            db1.add(rubric)
            db1.commit()
            db1.refresh(rubric)
            rubric_id = rubric.id
            
            db1.close()
            engine1.dispose()
            
            # Simulate restart - create new engine and session
            engine2 = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
            SessionLocal2 = sessionmaker(autocommit=False, autoflush=False, bind=engine2)
            
            # Verify connection works and data is accessible
            db2 = SessionLocal2()
            retrieved_rubric = db2.query(Rubric).filter(Rubric.id == rubric_id).first()
            
            assert retrieved_rubric is not None, "Data should be accessible after restart"
            assert retrieved_rubric.id == rubric_id, "Data should be unchanged after restart"
            assert retrieved_rubric.name == "Test Rubric", "Data should be unchanged after restart"
            
            db2.close()
            engine2.dispose()
            
        finally:
            if os.path.exists(db_path):
                os.unlink(db_path)