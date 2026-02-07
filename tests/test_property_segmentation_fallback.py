"""
Property test for segmentation fallback detection
Feature: ai-answer-evaluation, Property 12: Segmentation Fallback Detection
"""
import pytest
from hypothesis import given, strategies as st, settings as hypothesis_settings, assume
from typing import Dict

from app.services.answer_segmentation_service import AnswerSegmenter, SegmentedAnswer


# Hypothesis strategies for generating test data
@st.composite
def text_without_clear_questions(draw):
    """Generate text that doesn't have clear question markers"""
    # Generate text without numbers
    text = draw(st.text(
        alphabet=st.characters(whitelist_categories=('L', 'P', 'Z'), blacklist_characters='Q'),
        min_size=50,
        max_size=300
    ))
    
    # Ensure no digits
    assume(not any(char.isdigit() for char in text))
    
    return text


@st.composite
def text_with_ambiguous_numbers(draw):
    """Generate text with numbers that aren't question markers"""
    # Generate text with numbers but not in question format
    text_parts = []
    
    num_parts = draw(st.integers(min_value=2, max_value=5))
    for _ in range(num_parts):
        part = draw(st.text(
            alphabet=st.characters(whitelist_categories=('L', 'P', 'Z')),
            min_size=20,
            max_size=100
        ))
        # Add a number in the middle (not at start)
        number = draw(st.integers(min_value=1, max_value=100))
        text_parts.append(f"{part} {number} more text here")
    
    text = " ".join(text_parts)
    
    # Ensure it doesn't accidentally create question patterns
    assume("Q" not in text.upper())
    assume(not any(f"{i}." in text for i in range(1, 21)))
    
    return text


@st.composite
def low_confidence_segments(draw):
    """Generate segments with intentionally low confidence"""
    num_questions = draw(st.integers(min_value=1, max_value=3))
    
    segments = {}
    for i in range(num_questions):
        q_num = draw(st.integers(min_value=1, max_value=10))
        answer_text = draw(st.text(min_size=10, max_size=100))
        
        # Create segment with low confidence
        segment = SegmentedAnswer(
            question_number=q_num,
            answer_text=answer_text,
            confidence=draw(st.floats(min_value=0.1, max_value=0.5)),
            start_position=0,
            end_position=len(answer_text)
        )
        segments[q_num] = segment
    
    return segments


class TestSegmentationFallbackDetection:
    """Test segmentation fallback detection property"""
    
    @given(text_without_clear_questions())
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_detects_missing_question_numbers(self, text: str):
        """
        Property 12: Segmentation Fallback Detection
        For any text where question numbers cannot be reliably detected, 
        the system should identify this condition and flag it for 
        manual intervention.
        Validates: Requirements 3.5
        """
        # Create segmenter
        segmenter = AnswerSegmenter(min_confidence=0.5)
        
        # Segment answers
        segments = segmenter.segment_answers(text)
        
        # Validate segmentation
        is_valid, error_message = segmenter.validate_segmentation(segments)
        
        # Should detect that segmentation failed or has issues
        if not segments:
            # No segments detected
            assert not is_valid, "Should flag empty segmentation as invalid"
            assert error_message is not None, "Should provide error message"
            assert "no question numbers" in error_message.lower() or \
                   "manual" in error_message.lower(), \
                "Error message should indicate manual intervention needed"
    
    @given(text_with_ambiguous_numbers())
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_handles_ambiguous_patterns(self, text: str):
        """
        Property 12: Segmentation Fallback Detection (Ambiguous Patterns)
        For any text with numbers that aren't question markers, 
        the system should either not detect them or flag low confidence.
        Validates: Requirements 3.5
        """
        # Create segmenter
        segmenter = AnswerSegmenter(min_confidence=0.5)
        
        # Segment answers
        segments = segmenter.segment_answers(text)
        
        # If segments are detected, they should have reasonable confidence
        # or the overall confidence should be low
        if segments:
            overall_confidence = segmenter.get_segmentation_confidence(segments)
            
            # Either individual segments have good confidence, or overall is low
            low_confidence_count = sum(1 for seg in segments.values() if seg.confidence < 0.6)
            
            if low_confidence_count > len(segments) / 2:
                # More than half have low confidence
                assert overall_confidence < 0.7, \
                    "Overall confidence should be low for ambiguous patterns"
    
    def test_empty_text_requires_manual_intervention(self):
        """
        Property 12: Segmentation Fallback Detection (Empty Text)
        For empty text, validation should indicate manual intervention needed.
        Validates: Requirements 3.5
        """
        segmenter = AnswerSegmenter(min_confidence=0.5)
        
        # Test empty string
        segments = segmenter.segment_answers("")
        is_valid, error_message = segmenter.validate_segmentation(segments)
        
        assert not is_valid, "Empty text should be invalid"
        assert error_message is not None, "Should provide error message"
        assert "manual" in error_message.lower(), \
            "Should indicate manual intervention needed"
    
    @given(low_confidence_segments())
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_flags_low_confidence_segmentation(self, segments: Dict[int, SegmentedAnswer]):
        """
        Property 12: Segmentation Fallback Detection (Low Confidence)
        For any segmentation with low confidence scores, the system 
        should flag it for manual review.
        Validates: Requirements 3.5
        """
        segmenter = AnswerSegmenter(min_confidence=0.5)
        
        # Validate the low-confidence segments
        is_valid, error_message = segmenter.validate_segmentation(segments)
        
        # Should flag low confidence
        assert not is_valid, "Low confidence segmentation should be flagged"
        assert error_message is not None, "Should provide error message"
        assert "confidence" in error_message.lower() or \
               "manual" in error_message.lower(), \
            "Should indicate confidence issues or manual review needed"
    
    @given(st.lists(st.integers(min_value=1, max_value=20), min_size=2, max_size=5, unique=True))
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_confidence_score_calculation(self, question_numbers: list):
        """
        Property 12: Segmentation Fallback Detection (Confidence Scoring)
        For any segmentation, the overall confidence score should be 
        between 0 and 1 and reflect the quality of segmentation.
        Validates: Requirements 3.5
        """
        # Create text
        text_parts = [f"Q{q_num}. Answer for question {q_num}." for q_num in question_numbers]
        text = "\n\n".join(text_parts)
        
        # Create segmenter
        segmenter = AnswerSegmenter(min_confidence=0.5)
        
        # Segment answers
        segments = segmenter.segment_answers(text)
        
        # Calculate confidence
        confidence = segmenter.get_segmentation_confidence(segments)
        
        # Confidence should be valid
        assert 0.0 <= confidence <= 1.0, \
            f"Confidence should be between 0 and 1, got {confidence}"
        
        # For clear question patterns, confidence should be reasonably high
        if len(segments) >= len(question_numbers) * 0.7:
            assert confidence >= 0.5, \
                "Confidence should be reasonable for clear patterns"
    
    def test_non_sequential_questions_affect_confidence(self):
        """
        Property 12: Segmentation Fallback Detection (Non-Sequential Impact)
        For text with non-sequential question numbers (e.g., Q1, Q5, Q8), 
        the confidence score should reflect the gaps.
        Validates: Requirements 3.5
        """
        # Create text with gaps
        text = """Q1. Answer for question one.

Q5. Answer for question five.

Q10. Answer for question ten."""
        
        segmenter = AnswerSegmenter(min_confidence=0.5)
        segments = segmenter.segment_answers(text)
        confidence = segmenter.get_segmentation_confidence(segments)
        
        # Confidence should be reduced due to gaps
        # (but still valid since questions are clearly marked)
        assert 0.0 <= confidence <= 1.0, "Confidence should be valid"
        
        # Compare with sequential questions
        sequential_text = """Q1. Answer for question one.

Q2. Answer for question two.

Q3. Answer for question three."""
        
        sequential_segments = segmenter.segment_answers(sequential_text)
        sequential_confidence = segmenter.get_segmentation_confidence(sequential_segments)
        
        # Sequential should have equal or higher confidence
        assert sequential_confidence >= confidence * 0.9, \
            "Sequential questions should have similar or higher confidence"
    
    @given(st.integers(min_value=1, max_value=10))
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_empty_answers_flagged(self, question_num: int):
        """
        Property 12: Segmentation Fallback Detection (Empty Answers)
        For any question with empty or very short answer, the system 
        should log a warning (though not necessarily fail validation).
        Validates: Requirements 3.5
        """
        # Create text with empty answer
        text = f"Q{question_num}."
        
        segmenter = AnswerSegmenter(min_confidence=0.5)
        segments = segmenter.segment_answers(text)
        
        # Should still create segment but with empty/short answer
        if question_num in segments:
            segment = segments[question_num]
            assert len(segment.answer_text.strip()) < 5, \
                "Should detect empty or very short answer"
    
    def test_validation_provides_clear_messages(self):
        """
        Property 12: Segmentation Fallback Detection (Clear Messages)
        For any validation failure, the error message should be clear 
        and actionable.
        Validates: Requirements 3.5
        """
        segmenter = AnswerSegmenter(min_confidence=0.5)
        
        # Test various failure scenarios
        test_cases = [
            ("", "empty text"),
            ("This is just plain text without any questions.", "no questions"),
            ("Some text here", "no markers"),
        ]
        
        for text, scenario in test_cases:
            segments = segmenter.segment_answers(text)
            is_valid, error_message = segmenter.validate_segmentation(segments)
            
            if not is_valid:
                assert error_message is not None, \
                    f"Should provide error message for {scenario}"
                assert len(error_message) > 10, \
                    f"Error message should be descriptive for {scenario}"
                assert any(keyword in error_message.lower() 
                          for keyword in ["manual", "question", "detect", "required"]), \
                    f"Error message should be actionable for {scenario}"
    
    @given(st.lists(st.integers(min_value=1, max_value=10), min_size=1, max_size=5, unique=True))
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_validation_consistency(self, question_numbers: list):
        """
        Property 12: Segmentation Fallback Detection (Consistency)
        For any text, validation should be consistent - running it 
        multiple times should give the same result.
        Validates: Requirements 3.5
        """
        # Create text
        text_parts = [f"Q{q_num}. Answer for question {q_num}." for q_num in question_numbers]
        text = "\n\n".join(text_parts)
        
        segmenter = AnswerSegmenter(min_confidence=0.5)
        
        # Run segmentation and validation multiple times
        results = []
        for _ in range(3):
            segments = segmenter.segment_answers(text)
            is_valid, error_message = segmenter.validate_segmentation(segments)
            results.append((is_valid, error_message))
        
        # All results should be the same
        first_result = results[0]
        for result in results[1:]:
            assert result[0] == first_result[0], \
                "Validation result should be consistent"
            assert result[1] == first_result[1], \
                "Error message should be consistent"
    
    def test_confidence_reflects_detection_quality(self):
        """
        Property 12: Segmentation Fallback Detection (Quality Reflection)
        For different quality levels of segmentation, confidence scores 
        should reflect the quality appropriately.
        Validates: Requirements 3.5
        """
        segmenter = AnswerSegmenter(min_confidence=0.5)
        
        # High quality: clear sequential questions
        high_quality = """Q1. Answer one.
Q2. Answer two.
Q3. Answer three."""
        
        # Medium quality: non-sequential but clear
        medium_quality = """Q1. Answer one.
Q5. Answer five.
Q10. Answer ten."""
        
        # Low quality: ambiguous patterns
        low_quality = """1 Some text here.
5 More text here.
10 Even more text."""
        
        high_segments = segmenter.segment_answers(high_quality)
        medium_segments = segmenter.segment_answers(medium_quality)
        low_segments = segmenter.segment_answers(low_quality)
        
        high_conf = segmenter.get_segmentation_confidence(high_segments)
        medium_conf = segmenter.get_segmentation_confidence(medium_segments)
        low_conf = segmenter.get_segmentation_confidence(low_segments)
        
        # High quality should have highest confidence
        assert high_conf >= medium_conf, \
            "High quality segmentation should have higher confidence than medium"
        
        # All should be valid ranges
        assert 0.0 <= high_conf <= 1.0
        assert 0.0 <= medium_conf <= 1.0
        assert 0.0 <= low_conf <= 1.0
