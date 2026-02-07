"""
Property-based tests for answer matching identification

Feature: ai-answer-evaluation
Property 17: Answer Matching Identification
Validates: Requirements 5.4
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


# Strategy for generating student answers
answer_strategy = st.text(
    alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'), min_codepoint=32, max_codepoint=126),
    min_size=10,
    max_size=200
).filter(lambda x: x.strip())


# Strategy for generating key point descriptions
key_point_description_strategy = st.text(
    alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'), min_codepoint=32, max_codepoint=126),
    min_size=10,
    max_size=100
).filter(lambda x: x.strip())


@settings(max_examples=100, deadline=None)
@given(
    student_answer=answer_strategy,
    key_point_description=key_point_description_strategy,
    similarity_score=st.floats(min_value=0.6, max_value=1.0, allow_nan=False, allow_infinity=False)
)
def test_matched_text_returned_for_high_similarity(explanation_generator, student_answer,
                                                   key_point_description, similarity_score):
    """
    Property 17: Answer Matching Identification - High Similarity
    
    For any student answer and key points with high similarity (>= 0.6),
    the explanation should correctly identify and highlight the specific 
    text portions that matched each key point.
    
    Validates: Requirements 5.4
    """
    # Highlight matched text
    matched_text = explanation_generator.highlight_matched_text(
        student_answer, key_point_description, similarity_score
    )
    
    # Assert that matched text is returned for high similarity
    assert matched_text is not None, "Matched text should not be None"
    assert isinstance(matched_text, str), "Matched text should be a string"
    
    # For high similarity, matched text should not be empty
    assert len(matched_text) > 0, \
        f"Matched text should not be empty for similarity {similarity_score}"
    
    # Matched text should be a substring or related to the student answer
    # (allowing for truncation with "...")
    if "..." in matched_text:
        # Remove ellipsis and check if it's a substring
        text_without_ellipsis = matched_text.replace("...", "")
        assert any(part in student_answer for part in text_without_ellipsis.split() if len(part) > 3), \
            "Matched text should contain words from student answer"
    else:
        # Should be a substring of the answer
        assert matched_text in student_answer or any(word in student_answer for word in matched_text.split() if len(word) > 3), \
            "Matched text should be related to student answer"


@settings(max_examples=100, deadline=None)
@given(
    student_answer=answer_strategy,
    key_point_description=key_point_description_strategy,
    similarity_score=st.floats(min_value=0.0, max_value=0.59, allow_nan=False, allow_infinity=False)
)
def test_no_matched_text_for_low_similarity(explanation_generator, student_answer,
                                           key_point_description, similarity_score):
    """
    Property 17: Answer Matching Identification - Low Similarity
    
    For any student answer and key points with low similarity (< 0.6),
    the explanation should return empty matched text since there's no 
    significant match.
    
    Validates: Requirements 5.4
    """
    # Highlight matched text
    matched_text = explanation_generator.highlight_matched_text(
        student_answer, key_point_description, similarity_score
    )
    
    # Assert that matched text is empty for low similarity
    assert matched_text == "", \
        f"Matched text should be empty for low similarity {similarity_score}, got: {matched_text}"


@settings(max_examples=100, deadline=None)
@given(
    key_point_scores=st.lists(
        st.fixed_dictionaries({
            'key_point_id': st.uuids().map(str),
            'description': key_point_description_strategy,
            'max_marks': st.integers(min_value=1, max_value=10),
            'similarity_score': st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False),
            'marks_awarded': st.integers(min_value=0, max_value=10),
            'matched_text': st.text(max_size=100)
        }).filter(lambda kp: kp['marks_awarded'] <= kp['max_marks']),
        min_size=1,
        max_size=5
    ),
    student_answer=answer_strategy
)
def test_enrich_key_point_scores_populates_matched_text(explanation_generator, 
                                                        key_point_scores, student_answer):
    """
    Property: Enriching key point scores should populate matched_text
    
    For any list of key point scores, the enrich function should populate
    the matched_text field for each key point based on similarity.
    
    Validates: Requirements 5.4
    """
    # Enrich key point scores
    enriched_scores = explanation_generator.enrich_key_point_scores(
        student_answer, key_point_scores
    )
    
    # Assert that we have the same number of scores
    assert len(enriched_scores) == len(key_point_scores), \
        "Enriched scores should have same length as input"
    
    # Assert that each score has matched_text populated
    for enriched_kp in enriched_scores:
        assert 'matched_text' in enriched_kp, "Each score should have matched_text field"
        assert isinstance(enriched_kp['matched_text'], str), "matched_text should be a string"
        
        # Check consistency with similarity score
        similarity = enriched_kp['similarity_score']
        matched_text = enriched_kp['matched_text']
        
        if similarity >= 0.6:
            # High similarity should have non-empty matched text
            assert len(matched_text) > 0, \
                f"High similarity {similarity} should have non-empty matched text"
        else:
            # Low similarity should have empty matched text
            assert matched_text == "", \
                f"Low similarity {similarity} should have empty matched text"


def test_matched_text_with_empty_answer(explanation_generator):
    """
    Test that matched text returns empty string for empty answer
    """
    student_answer = ""
    key_point_description = "Photosynthesis is how plants produce energy"
    similarity_score = 0.8
    
    matched_text = explanation_generator.highlight_matched_text(
        student_answer, key_point_description, similarity_score
    )
    
    assert matched_text == "", "Empty answer should return empty matched text"


def test_matched_text_with_whitespace_answer(explanation_generator):
    """
    Test that matched text returns empty string for whitespace-only answer
    """
    student_answer = "   \n\t  "
    key_point_description = "Photosynthesis is how plants produce energy"
    similarity_score = 0.8
    
    matched_text = explanation_generator.highlight_matched_text(
        student_answer, key_point_description, similarity_score
    )
    
    assert matched_text == "", "Whitespace-only answer should return empty matched text"


def test_matched_text_identifies_relevant_portions(explanation_generator):
    """
    Test that matched text identifies relevant portions of the answer
    """
    student_answer = "Photosynthesis is the process by which plants convert light energy into chemical energy. This happens in the chloroplasts."
    key_point_description = "Photosynthesis converts light to chemical energy"
    similarity_score = 0.85
    
    matched_text = explanation_generator.highlight_matched_text(
        student_answer, key_point_description, similarity_score
    )
    
    # Should contain relevant keywords
    assert len(matched_text) > 0, "Should return matched text"
    assert any(word in matched_text.lower() for word in ['photosynthesis', 'light', 'energy', 'chemical']), \
        "Matched text should contain relevant keywords"


def test_matched_text_truncates_long_answers(explanation_generator):
    """
    Test that matched text truncates very long answers
    """
    # Create a very long answer
    student_answer = "Photosynthesis " * 50  # 750 characters
    key_point_description = "Photosynthesis is how plants produce energy"
    similarity_score = 0.9
    
    matched_text = explanation_generator.highlight_matched_text(
        student_answer, key_point_description, similarity_score
    )
    
    # Should be truncated
    assert len(matched_text) <= 203, "Long matched text should be truncated (200 chars + '...')"
    
    if len(matched_text) > 200:
        assert matched_text.endswith("..."), "Truncated text should end with '...'"


def test_enrich_preserves_original_fields(explanation_generator):
    """
    Test that enriching key point scores preserves original fields
    """
    student_answer = "Photosynthesis is the process by which plants make food"
    key_point_scores = [
        {
            'key_point_id': str(uuid.uuid4()),
            'description': 'Photosynthesis is how plants produce energy',
            'max_marks': 5,
            'similarity_score': 0.85,
            'marks_awarded': 5,
            'matched_text': ''
        }
    ]
    
    enriched_scores = explanation_generator.enrich_key_point_scores(
        student_answer, key_point_scores
    )
    
    # Check that original fields are preserved
    assert enriched_scores[0]['key_point_id'] == key_point_scores[0]['key_point_id']
    assert enriched_scores[0]['description'] == key_point_scores[0]['description']
    assert enriched_scores[0]['max_marks'] == key_point_scores[0]['max_marks']
    assert enriched_scores[0]['similarity_score'] == key_point_scores[0]['similarity_score']
    assert enriched_scores[0]['marks_awarded'] == key_point_scores[0]['marks_awarded']
    
    # Check that matched_text is updated
    assert enriched_scores[0]['matched_text'] != '', "matched_text should be populated"
