"""
Property-based tests for evaluation coverage completeness

Feature: ai-answer-evaluation
Property 13: Evaluation Coverage Completeness
Validates: Requirements 4.1
"""
import pytest
from hypothesis import given, strategies as st, settings
from app.services.evaluation_service import EvaluationService
import uuid


# Initialize evaluation service for tests
@pytest.fixture(scope="module")
def evaluation_service():
    """Fixture to provide evaluation service instance"""
    return EvaluationService()


# Strategy for generating key points
def key_point_strategy():
    """Generate a valid key point dictionary"""
    return st.fixed_dictionaries({
        'id': st.uuids().map(str),
        'description': st.text(
            alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'), min_codepoint=32, max_codepoint=126),
            min_size=5,
            max_size=100
        ).filter(lambda x: x.strip()),
        'marks': st.integers(min_value=1, max_value=10)
    })


# Strategy for generating student answers
answer_strategy = st.text(
    alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'), min_codepoint=32, max_codepoint=126),
    min_size=5,
    max_size=200
).filter(lambda x: x.strip())


@settings(max_examples=100, deadline=None)
@given(
    student_answer=answer_strategy,
    key_points=st.lists(key_point_strategy(), min_size=1, max_size=5)
)
def test_evaluation_covers_all_key_points(evaluation_service, student_answer, key_points):
    """
    Property 13: Evaluation Coverage Completeness
    
    For any segmented student answer and corresponding rubric question, 
    the evaluation engine should compare the answer against all key points 
    defined in the rubric.
    
    Validates: Requirements 4.1
    """
    # Evaluate answer against key points
    key_point_scores = evaluation_service.evaluate_answer_against_keypoints(
        student_answer, key_points
    )
    
    # Assert that we have a score for every key point
    assert len(key_point_scores) == len(key_points), \
        f"Expected {len(key_points)} key point scores, got {len(key_point_scores)}"
    
    # Assert that each key point was evaluated
    evaluated_ids = {kp.key_point_id for kp in key_point_scores}
    expected_ids = {kp['id'] for kp in key_points}
    
    assert evaluated_ids == expected_ids, \
        f"Not all key points were evaluated. Expected: {expected_ids}, Got: {evaluated_ids}"
    
    # Assert that each score has valid properties
    for kp_score in key_point_scores:
        assert kp_score.key_point_id is not None
        assert kp_score.description is not None
        assert kp_score.max_marks >= 0
        assert 0.0 <= kp_score.similarity_score <= 1.0
        assert 0 <= kp_score.marks_awarded <= kp_score.max_marks


@settings(max_examples=100, deadline=None)
@given(
    student_answer=answer_strategy,
    key_points=st.lists(key_point_strategy(), min_size=1, max_size=5)
)
def test_evaluate_question_covers_all_key_points(evaluation_service, student_answer, key_points):
    """
    Property: Question evaluation should cover all key points
    
    For any question evaluation, all key points should be evaluated and included in the result.
    """
    question_id = str(uuid.uuid4())
    question_number = 1
    max_marks = sum(kp['marks'] for kp in key_points)
    
    # Evaluate the question
    result = evaluation_service.evaluate_question(
        question_id=question_id,
        question_number=question_number,
        student_answer=student_answer,
        key_points=key_points,
        max_marks=max_marks
    )
    
    # Assert that all key points are in the result
    assert len(result.key_point_scores) == len(key_points), \
        f"Expected {len(key_points)} key point scores in result, got {len(result.key_point_scores)}"
    
    # Assert result properties
    assert result.question_id == question_id
    assert result.question_number == question_number
    assert result.max_marks == max_marks
    assert 0 <= result.total_marks <= result.max_marks


def test_empty_key_points_list(evaluation_service):
    """
    Test that evaluation handles empty key points list gracefully
    """
    student_answer = "This is a student answer"
    key_points = []
    
    key_point_scores = evaluation_service.evaluate_answer_against_keypoints(
        student_answer, key_points
    )
    
    assert len(key_point_scores) == 0, "Empty key points should result in empty scores"


def test_evaluation_with_single_key_point(evaluation_service):
    """
    Test that evaluation works correctly with a single key point
    """
    student_answer = "Photosynthesis is the process by which plants make food"
    key_points = [{
        'id': str(uuid.uuid4()),
        'description': 'Photosynthesis is how plants produce energy',
        'marks': 5
    }]
    
    key_point_scores = evaluation_service.evaluate_answer_against_keypoints(
        student_answer, key_points
    )
    
    assert len(key_point_scores) == 1
    assert key_point_scores[0].key_point_id == key_points[0]['id']
    assert key_point_scores[0].max_marks == 5
    assert 0 <= key_point_scores[0].marks_awarded <= 5
