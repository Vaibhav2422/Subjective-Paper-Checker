"""
Property-based tests for semantic similarity calculation

Feature: ai-answer-evaluation
Property 14: Semantic Similarity Calculation
Validates: Requirements 4.2
"""
import pytest
from hypothesis import given, strategies as st, settings
from app.services.evaluation_service import EvaluationService


# Initialize evaluation service for tests
@pytest.fixture(scope="module")
def evaluation_service():
    """Fixture to provide evaluation service instance"""
    return EvaluationService()


# Strategy for generating non-empty text strings (excluding whitespace-only)
text_strategy = st.text(
    alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'), min_codepoint=32, max_codepoint=126),
    min_size=1,
    max_size=200
).filter(lambda x: x.strip())  # Ensure text is not just whitespace


@settings(max_examples=100, deadline=None)  # Disable deadline for model loading
@given(text1=text_strategy, text2=text_strategy)
def test_similarity_score_range(evaluation_service, text1, text2):
    """
    Property 14: Semantic Similarity Calculation
    
    For any answer-keypoint comparison, the evaluation engine should use 
    Sentence-BERT to calculate semantic similarity and produce a score between 0 and 1.
    
    Validates: Requirements 4.2
    """
    # Calculate similarity
    similarity = evaluation_service.calculate_similarity(text1, text2)
    
    # Assert similarity is between 0 and 1
    assert 0.0 <= similarity <= 1.0, \
        f"Similarity score {similarity} is not between 0 and 1 for texts: '{text1}' and '{text2}'"


@settings(max_examples=100, deadline=None)  # Disable deadline for model loading
@given(text=text_strategy)
def test_self_similarity_is_high(evaluation_service, text):
    """
    Property: Self-similarity should be close to 1.0
    
    For any text compared with itself, the similarity should be very high (close to 1.0).
    """
    similarity = evaluation_service.calculate_similarity(text, text)
    
    # Self-similarity should be very high (allowing small floating point errors)
    assert similarity >= 0.99, \
        f"Self-similarity {similarity} is not close to 1.0 for text: '{text}'"


@settings(max_examples=100, deadline=None)  # Disable deadline for model loading
@given(text1=text_strategy, text2=text_strategy)
def test_similarity_is_symmetric(evaluation_service, text1, text2):
    """
    Property: Similarity calculation should be symmetric
    
    For any two texts, similarity(A, B) should equal similarity(B, A).
    """
    similarity_ab = evaluation_service.calculate_similarity(text1, text2)
    similarity_ba = evaluation_service.calculate_similarity(text2, text1)
    
    # Allow small floating point differences
    assert abs(similarity_ab - similarity_ba) < 0.0001, \
        f"Similarity is not symmetric: sim(A,B)={similarity_ab}, sim(B,A)={similarity_ba}"


def test_empty_text_similarity(evaluation_service):
    """
    Test that empty texts return 0.0 similarity
    """
    assert evaluation_service.calculate_similarity("", "") == 0.0
    assert evaluation_service.calculate_similarity("hello", "") == 0.0
    assert evaluation_service.calculate_similarity("", "world") == 0.0


def test_similar_texts_high_similarity(evaluation_service):
    """
    Test that semantically similar texts have high similarity scores
    """
    text1 = "The cat sat on the mat"
    text2 = "A cat was sitting on a mat"
    
    similarity = evaluation_service.calculate_similarity(text1, text2)
    
    # Similar texts should have high similarity (> 0.7)
    assert similarity > 0.7, \
        f"Similar texts have low similarity: {similarity}"


def test_dissimilar_texts_low_similarity(evaluation_service):
    """
    Test that semantically dissimilar texts have low similarity scores
    """
    text1 = "The weather is sunny today"
    text2 = "Mathematics is a complex subject"
    
    similarity = evaluation_service.calculate_similarity(text1, text2)
    
    # Dissimilar texts should have low similarity (< 0.5)
    assert similarity < 0.5, \
        f"Dissimilar texts have high similarity: {similarity}"
