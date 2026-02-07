"""
Property-based tests for explanation generation completeness

Feature: ai-answer-evaluation
Property 16: Explanation Generation Completeness
Validates: Requirements 5.1, 5.2, 5.3
"""
import pytest
from hypothesis import given, strategies as st, settings
from app.services.explanation_service import ExplanationGenerator
import uuid


# Initialize explanation generator for tests
@pytest.fixture(scope="module")
def explanation_generator():
    """Fixture to provide explanation generator instance"""
    return ExplanationGenerator()


# Strategy for generating key point scores
def key_point_score_strategy():
    """Generate a valid key point score dictionary"""
    return st.fixed_dictionaries({
        'key_point_id': st.uuids().map(str),
        'description': st.text(
            alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'), min_codepoint=32, max_codepoint=126),
            min_size=5,
            max_size=100
        ).filter(lambda x: x.strip()),
        'max_marks': st.integers(min_value=1, max_value=10),
        'similarity_score': st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False),
        'marks_awarded': st.integers(min_value=0, max_value=10),
        'matched_text': st.text(
            alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'), min_codepoint=32, max_codepoint=126),
            max_size=100
        )
    }).filter(lambda kp: kp['marks_awarded'] <= kp['max_marks'])


# Strategy for generating student answers
answer_strategy = st.text(
    alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'), min_codepoint=32, max_codepoint=126),
    min_size=5,
    max_size=200
).filter(lambda x: x.strip())


@settings(max_examples=100, deadline=None)
@given(
    student_answer=answer_strategy,
    key_point_scores=st.lists(key_point_score_strategy(), min_size=1, max_size=5),
    total_marks=st.integers(min_value=0, max_value=50),
    max_marks=st.integers(min_value=1, max_value=50)
)
def test_explanation_includes_marks_awarded(explanation_generator, student_answer, 
                                            key_point_scores, total_marks, max_marks):
    """
    Property 16: Explanation Generation Completeness - Marks Awarded
    
    For any completed evaluation, the system should generate explanations 
    that include marks awarded per key point.
    
    Validates: Requirements 5.1
    """
    # Ensure total_marks doesn't exceed max_marks
    total_marks = min(total_marks, max_marks)
    
    # Generate explanation
    explanation_text = explanation_generator.generate_explanation(
        student_answer, key_point_scores, total_marks, max_marks
    )
    
    # Assert explanation is not empty
    assert explanation_text, "Explanation should not be empty"
    
    # Assert explanation includes overall score
    assert f"{total_marks}/{max_marks}" in explanation_text, \
        "Explanation should include total marks"
    
    # Assert explanation includes marks for each key point
    for kp_score in key_point_scores:
        marks_awarded = kp_score['marks_awarded']
        max_kp_marks = kp_score['max_marks']
        
        # Check that marks are mentioned in the explanation
        assert f"{marks_awarded}/{max_kp_marks}" in explanation_text, \
            f"Explanation should include marks {marks_awarded}/{max_kp_marks} for key point"


@settings(max_examples=100, deadline=None)
@given(
    student_answer=answer_strategy,
    key_point_scores=st.lists(key_point_score_strategy(), min_size=1, max_size=5),
    total_marks=st.integers(min_value=0, max_value=50),
    max_marks=st.integers(min_value=1, max_value=50)
)
def test_explanation_includes_similarity_scores(explanation_generator, student_answer,
                                               key_point_scores, total_marks, max_marks):
    """
    Property 16: Explanation Generation Completeness - Similarity Scores
    
    For any completed evaluation, the system should show the semantic 
    similarity scores used for marking decisions.
    
    Validates: Requirements 5.3
    """
    # Ensure total_marks doesn't exceed max_marks
    total_marks = min(total_marks, max_marks)
    
    # Generate explanation
    explanation_text = explanation_generator.generate_explanation(
        student_answer, key_point_scores, total_marks, max_marks
    )
    
    # Assert explanation includes similarity scores
    for kp_score in key_point_scores:
        similarity = kp_score['similarity_score']
        
        # Check that similarity score is mentioned (formatted to 2 decimal places)
        similarity_str = f"{similarity:.2f}"
        assert similarity_str in explanation_text, \
            f"Explanation should include similarity score {similarity_str}"


@settings(max_examples=100, deadline=None)
@given(
    student_answer=answer_strategy,
    key_point_scores=st.lists(key_point_score_strategy(), min_size=1, max_size=5),
    total_marks=st.integers(min_value=0, max_value=50),
    max_marks=st.integers(min_value=1, max_value=50)
)
def test_explanation_identifies_missing_points(explanation_generator, student_answer,
                                              key_point_scores, total_marks, max_marks):
    """
    Property 16: Explanation Generation Completeness - Missing Points
    
    For any completed evaluation, the system should explain which key points 
    were missing or partially matched.
    
    Validates: Requirements 5.2
    """
    # Ensure total_marks doesn't exceed max_marks
    total_marks = min(total_marks, max_marks)
    
    # Generate explanation
    explanation_text = explanation_generator.generate_explanation(
        student_answer, key_point_scores, total_marks, max_marks
    )
    
    # Find missing key points (marks_awarded == 0)
    missing_points = [kp for kp in key_point_scores if kp['marks_awarded'] == 0]
    
    if missing_points:
        # Assert that explanation mentions missing points
        assert "Missing Key Points" in explanation_text or "Not matched" in explanation_text, \
            "Explanation should identify missing key points"
        
        # Assert that each missing point's description is mentioned
        for kp in missing_points:
            description = kp['description']
            # Check if at least part of the description is in the explanation
            # (truncated descriptions are acceptable)
            assert any(word in explanation_text for word in description.split()[:3] if len(word) > 3), \
                f"Explanation should mention missing key point: {description[:30]}..."


@settings(max_examples=100, deadline=None)
@given(
    student_answer=answer_strategy,
    key_point_scores=st.lists(key_point_score_strategy(), min_size=1, max_size=5),
    total_marks=st.integers(min_value=0, max_value=50),
    max_marks=st.integers(min_value=1, max_value=50)
)
def test_comprehensive_explanation_structure(explanation_generator, student_answer,
                                            key_point_scores, total_marks, max_marks):
    """
    Property: Comprehensive explanation should have complete structure
    
    For any evaluation, the comprehensive explanation object should contain
    all required fields: marks_breakdown, matched_concepts, missing_concepts,
    improvement_suggestions, and similarity_scores.
    """
    # Ensure total_marks doesn't exceed max_marks
    total_marks = min(total_marks, max_marks)
    
    # Generate comprehensive explanation
    explanation = explanation_generator.generate_comprehensive_explanation(
        student_answer, key_point_scores, total_marks, max_marks
    )
    
    # Assert all required fields are present
    assert hasattr(explanation, 'marks_breakdown'), "Should have marks_breakdown"
    assert hasattr(explanation, 'matched_concepts'), "Should have matched_concepts"
    assert hasattr(explanation, 'missing_concepts'), "Should have missing_concepts"
    assert hasattr(explanation, 'improvement_suggestions'), "Should have improvement_suggestions"
    assert hasattr(explanation, 'similarity_scores'), "Should have similarity_scores"
    
    # Assert fields are of correct types
    assert isinstance(explanation.marks_breakdown, dict), "marks_breakdown should be a dict"
    assert isinstance(explanation.matched_concepts, list), "matched_concepts should be a list"
    assert isinstance(explanation.missing_concepts, list), "missing_concepts should be a list"
    assert isinstance(explanation.improvement_suggestions, list), "improvement_suggestions should be a list"
    assert isinstance(explanation.similarity_scores, dict), "similarity_scores should be a dict"
    
    # Assert that marks_breakdown has entries for all key points
    assert len(explanation.marks_breakdown) == len(key_point_scores), \
        "marks_breakdown should have entry for each key point"
    
    # Assert that similarity_scores has entries for all key points
    assert len(explanation.similarity_scores) == len(key_point_scores), \
        "similarity_scores should have entry for each key point"


def test_explanation_with_all_points_matched(explanation_generator):
    """
    Test explanation when all key points are fully matched
    """
    student_answer = "Photosynthesis is the process by which plants make food using sunlight"
    key_point_scores = [
        {
            'key_point_id': str(uuid.uuid4()),
            'description': 'Photosynthesis is how plants produce energy',
            'max_marks': 5,
            'similarity_score': 0.85,
            'marks_awarded': 5,
            'matched_text': 'Photosynthesis is the process by which plants make food'
        }
    ]
    
    explanation_text = explanation_generator.generate_explanation(
        student_answer, key_point_scores, 5, 5
    )
    
    assert "5/5" in explanation_text
    assert "0.85" in explanation_text
    assert "Missing Key Points" not in explanation_text


def test_explanation_with_no_points_matched(explanation_generator):
    """
    Test explanation when no key points are matched
    """
    student_answer = "The sky is blue"
    key_point_scores = [
        {
            'key_point_id': str(uuid.uuid4()),
            'description': 'Photosynthesis is how plants produce energy',
            'max_marks': 5,
            'similarity_score': 0.1,
            'marks_awarded': 0,
            'matched_text': ''
        }
    ]
    
    explanation_text = explanation_generator.generate_explanation(
        student_answer, key_point_scores, 0, 5
    )
    
    assert "0/5" in explanation_text
    assert "Missing Key Points" in explanation_text
    assert "Photosynthesis" in explanation_text


def test_explanation_with_partial_match(explanation_generator):
    """
    Test explanation when key points are partially matched
    """
    student_answer = "Plants use light to make food"
    key_point_scores = [
        {
            'key_point_id': str(uuid.uuid4()),
            'description': 'Photosynthesis is how plants produce energy using sunlight and chlorophyll',
            'max_marks': 5,
            'similarity_score': 0.65,
            'marks_awarded': 2,
            'matched_text': 'Plants use light to make food'
        }
    ]
    
    explanation_text = explanation_generator.generate_explanation(
        student_answer, key_point_scores, 2, 5
    )
    
    assert "2/5" in explanation_text
    assert "0.65" in explanation_text
    assert "Partially matched" in explanation_text or "~" in explanation_text
