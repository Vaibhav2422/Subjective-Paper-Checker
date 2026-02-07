"""
Property test for rubric retrieval completeness
Feature: ai-answer-evaluation, Property 3: Rubric Retrieval Completeness
"""
import pytest
from hypothesis import given, strategies as st, settings, HealthCheck
from sqlalchemy.orm import Session
import tempfile
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from typing import List

from app.models.rubric import Rubric, Question, KeyPoint
from app.schemas.rubric import RubricCreate, QuestionCreate, KeyPointCreate
from app.services.rubric_service import RubricService
from app.core.database import Base


# Hypothesis strategies for generating test data
@st.composite
def key_point_data(draw):
    """Generate valid key point data"""
    return KeyPointCreate(
        description=draw(st.text(min_size=1, max_size=100, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd', 'Pc', 'Pd', 'Zs')))),
        marks=draw(st.integers(min_value=1, max_value=5)),
        keywords=draw(st.one_of(
            st.none(),
            st.lists(st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'))), min_size=1, max_size=3)
        ))
    )


@st.composite
def question_data(draw):
    """Generate valid question data with key points that don't exceed max marks"""
    key_points = draw(st.lists(key_point_data(), min_size=1, max_size=3))
    total_key_point_marks = sum(kp.marks for kp in key_points)
    max_marks = max(total_key_point_marks, draw(st.integers(min_value=total_key_point_marks, max_value=total_key_point_marks + 10)))
    
    return QuestionCreate(
        question_number=draw(st.integers(min_value=1, max_value=100)),
        question_text=draw(st.text(min_size=1, max_size=200, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd', 'Pc', 'Pd', 'Zs', 'Po')))),
        max_marks=max_marks,
        model_answer=draw(st.one_of(
            st.none(),
            st.text(min_size=1, max_size=500, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd', 'Pc', 'Pd', 'Zs', 'Po')))
        )),
        key_points=key_points
    )


@st.composite
def rubric_data(draw):
    """Generate valid rubric data"""
    return RubricCreate(
        name=draw(st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd', 'Pc', 'Pd', 'Zs')))),
        questions=draw(st.lists(question_data(), min_size=1, max_size=5))
    )


class TestRubricRetrievalCompleteness:
    """Test rubric retrieval completeness property"""
    
    @given(st.lists(rubric_data(), min_size=1, max_size=10))
    @settings(suppress_health_check=[HealthCheck.function_scoped_fixture], max_examples=50, deadline=None)
    def test_rubric_retrieval_completeness_property(self, rubric_list: List[RubricCreate]):
        """
        Property 3: Rubric Retrieval Completeness
        For any set of previously created rubrics, retrieving all rubrics should return 
        exactly the same rubrics that were successfully stored.
        Validates: Requirements 1.4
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
                
                # Store all created rubrics for comparison
                created_rubrics = []
                
                # Create all rubrics in the database
                for rubric_data in rubric_list:
                    created_rubric = service.create_rubric(rubric_data)
                    created_rubrics.append(created_rubric)
                
                # Retrieve all rubrics
                retrieved_rubrics = service.get_rubrics()
                
                # Verify retrieval completeness
                assert len(retrieved_rubrics) == len(created_rubrics), "Should retrieve exactly the same number of rubrics that were created"
                
                # Create sets of rubric IDs for comparison
                created_ids = {rubric.id for rubric in created_rubrics}
                retrieved_ids = {rubric.id for rubric in retrieved_rubrics}
                
                assert created_ids == retrieved_ids, "Should retrieve exactly the same rubrics that were created"
                
                # Verify each retrieved rubric matches its created counterpart
                retrieved_by_id = {rubric.id: rubric for rubric in retrieved_rubrics}
                
                for created_rubric in created_rubrics:
                    retrieved_rubric = retrieved_by_id[created_rubric.id]
                    
                    # Verify rubric-level data
                    assert retrieved_rubric.name == created_rubric.name, "Rubric name should be preserved"
                    assert retrieved_rubric.created_at == created_rubric.created_at, "Creation timestamp should be preserved"
                    assert len(retrieved_rubric.questions) == len(created_rubric.questions), "All questions should be retrieved"
                    
                    # Verify question-level data
                    created_questions_by_number = {q.question_number: q for q in created_rubric.questions}
                    retrieved_questions_by_number = {q.question_number: q for q in retrieved_rubric.questions}
                    
                    assert set(created_questions_by_number.keys()) == set(retrieved_questions_by_number.keys()), "All question numbers should be preserved"
                    
                    for question_number in created_questions_by_number.keys():
                        created_q = created_questions_by_number[question_number]
                        retrieved_q = retrieved_questions_by_number[question_number]
                        
                        assert retrieved_q.question_text == created_q.question_text, "Question text should be preserved"
                        assert retrieved_q.max_marks == created_q.max_marks, "Max marks should be preserved"
                        assert retrieved_q.model_answer == created_q.model_answer, "Model answer should be preserved"
                        assert len(retrieved_q.key_points) == len(created_q.key_points), "All key points should be retrieved"
                        
                        # Verify key point data
                        created_kp_descriptions = {kp.description for kp in created_q.key_points}
                        retrieved_kp_descriptions = {kp.description for kp in retrieved_q.key_points}
                        
                        assert created_kp_descriptions == retrieved_kp_descriptions, "All key point descriptions should be preserved"
                        
                        # Verify key point details
                        created_kp_by_desc = {kp.description: kp for kp in created_q.key_points}
                        retrieved_kp_by_desc = {kp.description: kp for kp in retrieved_q.key_points}
                        
                        for desc in created_kp_descriptions:
                            created_kp = created_kp_by_desc[desc]
                            retrieved_kp = retrieved_kp_by_desc[desc]
                            
                            assert retrieved_kp.marks == created_kp.marks, "Key point marks should be preserved"
                            assert retrieved_kp.keywords == created_kp.keywords, "Key point keywords should be preserved"
                
                # Test pagination functionality
                if len(created_rubrics) > 1:
                    # Test with limit
                    limited_rubrics = service.get_rubrics(skip=0, limit=1)
                    assert len(limited_rubrics) == 1, "Pagination limit should be respected"
                    
                    # Test with skip
                    if len(created_rubrics) > 2:
                        skipped_rubrics = service.get_rubrics(skip=1, limit=100)
                        assert len(skipped_rubrics) == len(created_rubrics) - 1, "Pagination skip should be respected"
                
                # Test individual rubric retrieval
                for created_rubric in created_rubrics:
                    individual_rubric = service.get_rubric(created_rubric.id)
                    assert individual_rubric is not None, "Should be able to retrieve individual rubrics"
                    assert individual_rubric.id == created_rubric.id, "Retrieved rubric should have correct ID"
                    assert individual_rubric.name == created_rubric.name, "Retrieved rubric should have correct name"
                
                # Test retrieval of non-existent rubric
                non_existent_rubric = service.get_rubric("non-existent-id")
                assert non_existent_rubric is None, "Should return None for non-existent rubric"
            
            finally:
                db_session.close()
                
        finally:
            # Cleanup
            try:
                os.unlink(db_path)
            except (OSError, PermissionError):
                pass  # Ignore cleanup errors