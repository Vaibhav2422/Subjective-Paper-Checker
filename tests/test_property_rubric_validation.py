"""
Property test for rubric validation enforcement
Feature: ai-answer-evaluation, Property 2: Rubric Validation Enforcement
"""
import pytest
from hypothesis import given, strategies as st, settings, HealthCheck
from sqlalchemy.orm import Session
import tempfile
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi import HTTPException

from app.models.rubric import Rubric, Question, KeyPoint
from app.schemas.rubric import RubricCreate, QuestionCreate, KeyPointCreate
from app.services.rubric_service import RubricService
from app.core.database import Base


# Hypothesis strategies for generating test data
@st.composite
def invalid_rubric_data(draw):
    """Generate rubric data where key point marks exceed max marks"""
    # Generate a question with max marks
    max_marks = draw(st.integers(min_value=1, max_value=20))
    
    # Generate key points that exceed max marks
    excess_marks = draw(st.integers(min_value=1, max_value=10))
    total_key_point_marks = max_marks + excess_marks
    
    # Distribute the excess marks across multiple key points
    num_key_points = draw(st.integers(min_value=1, max_value=5))
    key_point_marks = []
    remaining_marks = total_key_point_marks
    
    for i in range(num_key_points - 1):
        # Ensure we have at least 1 mark for each remaining key point
        min_marks_for_remaining = num_key_points - i - 1
        max_available = remaining_marks - min_marks_for_remaining
        
        # Only draw if we have a valid range
        if max_available >= 1:
            marks = draw(st.integers(min_value=1, max_value=min(max_available, 15)))
        else:
            marks = 1
        
        key_point_marks.append(marks)
        remaining_marks -= marks
    
    # Add the remaining marks to the last key point (ensure at least 1)
    key_point_marks.append(max(1, remaining_marks))
    
    # Create key points
    key_points = []
    for marks in key_point_marks:
        key_points.append(KeyPointCreate(
            description=draw(st.text(min_size=1, max_size=100, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd', 'Pc', 'Pd', 'Zs')))),
            marks=marks,
            keywords=draw(st.one_of(
                st.none(),
                st.lists(st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'))), min_size=1, max_size=3)
            ))
        ))
    
    question = QuestionCreate(
        question_number=draw(st.integers(min_value=1, max_value=100)),
        question_text=draw(st.text(min_size=1, max_size=200, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd', 'Pc', 'Pd', 'Zs', 'Po')))),
        max_marks=max_marks,
        model_answer=draw(st.one_of(
            st.none(),
            st.text(min_size=1, max_size=500, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd', 'Pc', 'Pd', 'Zs', 'Po')))
        )),
        key_points=key_points
    )
    
    return RubricCreate(
        name=draw(st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd', 'Pc', 'Pd', 'Zs')))),
        questions=[question]
    )


class TestRubricValidationEnforcement:
    """Test rubric validation enforcement property"""
    
    @given(invalid_rubric_data())
    @settings(suppress_health_check=[HealthCheck.function_scoped_fixture], max_examples=100, deadline=None)
    def test_rubric_validation_enforcement_property(self, invalid_rubric_data: RubricCreate):
        """
        Property 2: Rubric Validation Enforcement
        For any rubric where the sum of key point marks exceeds the maximum marks for a question, 
        the system should reject the rubric and return a validation error.
        Validates: Requirements 1.5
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
                # Create service
                service = RubricService(db_session)
                
                # Verify that the test data is actually invalid
                for question in invalid_rubric_data.questions:
                    total_key_point_marks = sum(kp.marks for kp in question.key_points)
                    assert total_key_point_marks > question.max_marks, "Test data should have invalid marks distribution"
                
                # Attempt to create rubric - should raise HTTPException
                with pytest.raises(HTTPException) as exc_info:
                    service.create_rubric(invalid_rubric_data)
                
                # Verify the exception details
                assert exc_info.value.status_code == 400, "Should return 400 Bad Request"
                assert "exceed maximum marks" in str(exc_info.value.detail), "Error message should mention exceeding marks"
                
                # Verify no rubric was created in the database
                rubrics_count = db_session.query(Rubric).count()
                assert rubrics_count == 0, "No rubric should be created when validation fails"
                
                # Verify no questions were created in the database
                questions_count = db_session.query(Question).count()
                assert questions_count == 0, "No questions should be created when validation fails"
                
                # Verify no key points were created in the database
                key_points_count = db_session.query(KeyPoint).count()
                assert key_points_count == 0, "No key points should be created when validation fails"
            
            finally:
                db_session.close()
                
        finally:
            # Cleanup
            try:
                os.unlink(db_path)
            except (OSError, PermissionError):
                pass  # Ignore cleanup errors