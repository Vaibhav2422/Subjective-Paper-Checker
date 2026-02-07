"""
Property test for rubric data completeness
Feature: ai-answer-evaluation, Property 1: Rubric Data Completeness
"""
import pytest
from hypothesis import given, strategies as st, settings, HealthCheck
from sqlalchemy.orm import Session
import tempfile
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models.rubric import Rubric, Question, KeyPoint
from app.schemas.rubric import RubricCreate, QuestionCreate, KeyPointCreate
from app.core.database import Base


# Hypothesis strategies for generating test data
@st.composite
def key_point_data(draw):
    """Generate valid key point data"""
    return KeyPointCreate(
        description=draw(st.text(min_size=1, max_size=100, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd', 'Pc', 'Pd', 'Zs')))),
        marks=draw(st.integers(min_value=1, max_value=10)),
        keywords=draw(st.one_of(
            st.none(),
            st.lists(st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'))), min_size=1, max_size=5)
        ))
    )


@st.composite
def question_data(draw):
    """Generate valid question data"""
    return QuestionCreate(
        question_number=draw(st.integers(min_value=1, max_value=100)),
        question_text=draw(st.text(min_size=1, max_size=200, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd', 'Pc', 'Pd', 'Zs', 'Po')))),
        max_marks=draw(st.integers(min_value=1, max_value=100)),
        model_answer=draw(st.one_of(
            st.none(),
            st.text(min_size=1, max_size=500, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd', 'Pc', 'Pd', 'Zs', 'Po')))
        )),
        key_points=draw(st.lists(key_point_data(), min_size=1, max_size=5))
    )


@st.composite
def rubric_data(draw):
    """Generate valid rubric data"""
    return RubricCreate(
        name=draw(st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd', 'Pc', 'Pd', 'Zs')))),
        questions=draw(st.lists(question_data(), min_size=1, max_size=10))
    )


class TestRubricDataCompleteness:
    """Test rubric data completeness property"""
    
    @given(rubric_data())
    @settings(suppress_health_check=[HealthCheck.function_scoped_fixture], max_examples=100, deadline=None)
    def test_rubric_data_completeness_property(self, rubric_create_data: RubricCreate):
        """
        Property 1: Rubric Data Completeness
        For any rubric creation request with valid data (question text, maximum marks, key points, 
        marks per key point, model answers), the system should successfully store all provided 
        fields and make them retrievable with a unique identifier.
        Validates: Requirements 1.2, 1.3, 8.1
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
                # Create rubric in database
                rubric = Rubric(name=rubric_create_data.name)
                db_session.add(rubric)
                db_session.flush()
                
                # Store original data for comparison
                original_questions = []
                
                # Create questions and key points
                for q_data in rubric_create_data.questions:
                    question = Question(
                        rubric_id=rubric.id,
                        question_number=q_data.question_number,
                        question_text=q_data.question_text,
                        max_marks=q_data.max_marks,
                        model_answer=q_data.model_answer
                    )
                    db_session.add(question)
                    db_session.flush()
                    
                    original_key_points = []
                    for kp_data in q_data.key_points:
                        key_point = KeyPoint(
                            question_id=question.id,
                            description=kp_data.description,
                            marks=kp_data.marks,
                            keywords=kp_data.keywords
                        )
                        db_session.add(key_point)
                        original_key_points.append(kp_data)
                    
                    original_questions.append((q_data, original_key_points))
                
                db_session.commit()
                
                # Retrieve the rubric and verify all data is preserved
                retrieved_rubric = db_session.query(Rubric).filter(Rubric.id == rubric.id).first()
                
                # Verify rubric data completeness
                assert retrieved_rubric is not None, "Rubric should be retrievable"
                assert retrieved_rubric.id is not None, "Rubric should have unique identifier"
                assert retrieved_rubric.name == rubric_create_data.name, "Rubric name should be preserved"
                assert retrieved_rubric.created_at is not None, "Rubric should have creation timestamp"
                
                # Verify questions data completeness
                assert len(retrieved_rubric.questions) == len(rubric_create_data.questions), "All questions should be stored"
                
                for i, question in enumerate(retrieved_rubric.questions):
                    original_q_data, original_kp_data = original_questions[i]
                    
                    assert question.id is not None, "Question should have unique identifier"
                    assert question.rubric_id == retrieved_rubric.id, "Question should be linked to rubric"
                    assert question.question_number == original_q_data.question_number, "Question number should be preserved"
                    assert question.question_text == original_q_data.question_text, "Question text should be preserved"
                    assert question.max_marks == original_q_data.max_marks, "Max marks should be preserved"
                    assert question.model_answer == original_q_data.model_answer, "Model answer should be preserved"
                    assert question.created_at is not None, "Question should have creation timestamp"
                    
                    # Verify key points data completeness
                    assert len(question.key_points) == len(original_kp_data), "All key points should be stored"
                    
                    for j, key_point in enumerate(question.key_points):
                        original_kp = original_kp_data[j]
                        
                        assert key_point.id is not None, "Key point should have unique identifier"
                        assert key_point.question_id == question.id, "Key point should be linked to question"
                        assert key_point.description == original_kp.description, "Key point description should be preserved"
                        assert key_point.marks == original_kp.marks, "Key point marks should be preserved"
                        assert key_point.keywords == original_kp.keywords, "Key point keywords should be preserved"
                        assert key_point.created_at is not None, "Key point should have creation timestamp"
            
            finally:
                db_session.close()
                
        finally:
            # Cleanup
            try:
                os.unlink(db_path)
            except (OSError, PermissionError):
                pass  # Ignore cleanup errors