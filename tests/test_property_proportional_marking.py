"""
Property-based tests for proportional marking logic

Feature: ai-answer-evaluation
Property 15: Proportional Marking Logic
Validates: Requirements 4.3, 4.4, 4.5
"""
import pytest
from hypothesis import given, strategies as st, settings, assume
from app.services.evaluation_service import EvaluationService


# Initialize evaluation service for tests
@pytest.fixture(scope="module")
def evaluation_service():
    """Fixture to provide evaluation service instance"""
    return EvaluationService()


# Strategy for similarity scores
similarity_strategy = st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False)

# Strategy for max marks
max_marks_strategy = st.integers(min_value=1, max_value=20)


@settings(max_examples=100)
@given(similarity=similarity_strategy, max_marks=max_marks_strategy)
def test_proportional_marking_thresholds(evaluation_service, similarity, max_marks):
    """
    Property 15: Proportional Marking Logic
    
    For any semantic similarity score and maximum marks, the system should award marks 
    proportionally: full marks for similarity >= 0.8, proportional marks for 0.6-0.8, 
    and zero marks for < 0.6.
    
    Validates: Requirements 4.3, 4.4, 4.5
    """
    marks = evaluation_service.calculate_marks_from_similarity(similarity, max_marks)
    
    # Assert marks are within valid range
    assert 0 <= marks <= max_marks, \
        f"Marks {marks} not in valid range [0, {max_marks}] for similarity {similarity}"
    
    # Test threshold-based marking
    if similarity >= 0.8:
        # Full marks for high similarity
        assert marks == max_marks, \
            f"Expected full marks ({max_marks}) for similarity {similarity:.4f}, got {marks}"
    elif similarity >= 0.6:
        # Partial marks for medium similarity (at least 1 if max_marks > 0)
        assert 0 < marks <= max_marks, \
            f"Expected partial marks for similarity {similarity:.4f}, got {marks}"
    else:
        # Zero marks for low similarity
        assert marks == 0, \
            f"Expected zero marks for similarity {similarity:.4f}, got {marks}"


@settings(max_examples=100)
@given(max_marks=max_marks_strategy)
def test_full_marks_for_high_similarity(evaluation_service, max_marks):
    """
    Property: High similarity (>= 0.8) should always award full marks
    """
    # Test various high similarity values
    for similarity in [0.8, 0.85, 0.9, 0.95, 1.0]:
        marks = evaluation_service.calculate_marks_from_similarity(similarity, max_marks)
        assert marks == max_marks, \
            f"Expected full marks ({max_marks}) for similarity {similarity}, got {marks}"


@settings(max_examples=100)
@given(max_marks=max_marks_strategy)
def test_zero_marks_for_low_similarity(evaluation_service, max_marks):
    """
    Property: Low similarity (< 0.6) should always award zero marks
    """
    # Test various low similarity values
    for similarity in [0.0, 0.1, 0.3, 0.5, 0.59]:
        marks = evaluation_service.calculate_marks_from_similarity(similarity, max_marks)
        assert marks == 0, \
            f"Expected zero marks for similarity {similarity}, got {marks}"


@settings(max_examples=100)
@given(
    similarity=st.floats(min_value=0.6, max_value=0.8, allow_nan=False, allow_infinity=False),
    max_marks=max_marks_strategy
)
def test_partial_marks_for_medium_similarity(evaluation_service, similarity, max_marks):
    """
    Property: Medium similarity (0.6-0.8) should award partial marks proportionally
    """
    marks = evaluation_service.calculate_marks_from_similarity(similarity, max_marks)
    
    # Should be between 0 and max_marks (inclusive)
    assert 0 < marks <= max_marks, \
        f"Expected partial marks for similarity {similarity:.4f}, got {marks}/{max_marks}"
    
    # For max_marks > 1 and similarity < 0.8, marks should be less than max_marks
    if max_marks > 1 and similarity < 0.8:
        assert marks < max_marks, \
            f"Expected marks < max_marks for similarity {similarity:.4f} < 0.8, got {marks}/{max_marks}"


@settings(max_examples=100)
@given(
    similarity1=st.floats(min_value=0.6, max_value=0.8, allow_nan=False, allow_infinity=False),
    similarity2=st.floats(min_value=0.6, max_value=0.8, allow_nan=False, allow_infinity=False),
    max_marks=max_marks_strategy
)
def test_proportional_marking_monotonicity(evaluation_service, similarity1, similarity2, max_marks):
    """
    Property: Higher similarity should never result in fewer marks
    
    For any two similarity scores, if sim1 > sim2, then marks(sim1) >= marks(sim2)
    """
    assume(abs(similarity1 - similarity2) > 0.01)  # Avoid floating point comparison issues
    
    marks1 = evaluation_service.calculate_marks_from_similarity(similarity1, max_marks)
    marks2 = evaluation_service.calculate_marks_from_similarity(similarity2, max_marks)
    
    if similarity1 > similarity2:
        assert marks1 >= marks2, \
            f"Higher similarity {similarity1:.4f} resulted in fewer marks ({marks1}) than lower similarity {similarity2:.4f} ({marks2})"
    elif similarity2 > similarity1:
        assert marks2 >= marks1, \
            f"Higher similarity {similarity2:.4f} resulted in fewer marks ({marks2}) than lower similarity {similarity1:.4f} ({marks1})"


def test_boundary_conditions(evaluation_service):
    """
    Test exact boundary conditions for marking thresholds
    """
    max_marks = 10
    
    # Test exact boundaries
    assert evaluation_service.calculate_marks_from_similarity(0.8, max_marks) == max_marks
    assert evaluation_service.calculate_marks_from_similarity(0.6, max_marks) >= 1
    assert evaluation_service.calculate_marks_from_similarity(0.59, max_marks) == 0
    assert evaluation_service.calculate_marks_from_similarity(1.0, max_marks) == max_marks
    assert evaluation_service.calculate_marks_from_similarity(0.0, max_marks) == 0


def test_zero_max_marks(evaluation_service):
    """
    Test that zero max marks always results in zero marks awarded
    """
    for similarity in [0.0, 0.5, 0.7, 0.9, 1.0]:
        marks = evaluation_service.calculate_marks_from_similarity(similarity, 0)
        assert marks == 0, f"Expected 0 marks for max_marks=0, got {marks}"
