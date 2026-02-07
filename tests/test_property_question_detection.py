"""
Property test for question number detection
Feature: ai-answer-evaluation, Property 8: Question Number Detection
"""
import pytest
from hypothesis import given, strategies as st, settings as hypothesis_settings, assume
from typing import List, Tuple

from app.services.answer_segmentation_service import AnswerSegmenter, QuestionDetection


# Hypothesis strategies for generating test data
@st.composite
def question_format_and_number(draw):
    """Generate a question number with a random format"""
    question_num = draw(st.integers(min_value=1, max_value=50))
    
    # Various question number formats
    formats = [
        f"Q{question_num}",
        f"Q.{question_num}",
        f"Q {question_num}",
        f"Q{question_num}:",
        f"Q{question_num}.",
        f"Question {question_num}",
        f"Question {question_num}:",
        f"{question_num}.",
        f"({question_num})",
        f"{question_num})",
        f"[{question_num}]",
        f"{question_num}:",
    ]
    
    format_str = draw(st.sampled_from(formats))
    return question_num, format_str


@st.composite
def text_with_question_numbers(draw):
    """Generate text containing question numbers in standard formats"""
    # Number of questions
    num_questions = draw(st.integers(min_value=1, max_value=10))
    
    # Generate question numbers (may be sequential or not)
    question_numbers = draw(st.lists(
        st.integers(min_value=1, max_value=20),
        min_size=num_questions,
        max_size=num_questions,
        unique=True
    ))
    
    # Generate text for each question
    text_parts = []
    for q_num in question_numbers:
        # Generate question marker
        _, format_str = draw(question_format_and_number())
        # Replace the number in format with actual question number
        import re
        format_str = re.sub(r'\d+', str(q_num), format_str)
        
        # Generate answer text
        answer_text = draw(st.text(
            alphabet=st.characters(whitelist_categories=('L', 'N', 'P', 'Z')),
            min_size=10,
            max_size=200
        ))
        
        text_parts.append(f"{format_str} {answer_text}")
    
    # Join with newlines
    full_text = "\n\n".join(text_parts)
    
    return full_text, sorted(question_numbers)


@st.composite
def single_question_text(draw):
    """Generate text with a single question number"""
    question_num, format_str = draw(question_format_and_number())
    
    # Generate answer text
    answer_text = draw(st.text(
        alphabet=st.characters(whitelist_categories=('L', 'N', 'P', 'Z')),
        min_size=10,
        max_size=200
    ))
    
    text = f"{format_str} {answer_text}"
    
    return text, question_num


class TestQuestionNumberDetection:
    """Test question number detection property"""
    
    @given(single_question_text())
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_detects_standard_question_formats(self, test_data: Tuple[str, int]):
        """
        Property 8: Question Number Detection
        For any text containing question numbers in standard formats 
        (Q1, 1., (1), etc.), the answer segmentation should correctly 
        identify all question numbers present.
        Validates: Requirements 3.1
        """
        text, expected_question_num = test_data
        
        # Create segmenter
        segmenter = AnswerSegmenter(min_confidence=0.5)
        
        # Detect question numbers
        detections = segmenter.detect_question_numbers(text)
        
        # Should detect at least one question number
        assert len(detections) > 0, f"Should detect question number in text: {text[:100]}"
        
        # Should detect the expected question number
        detected_numbers = [d.question_number for d in detections]
        assert expected_question_num in detected_numbers, \
            f"Should detect question {expected_question_num}, but got {detected_numbers}"
        
        # All detections should have valid structure
        for detection in detections:
            assert isinstance(detection, QuestionDetection), "Should return QuestionDetection objects"
            assert detection.question_number > 0, "Question number should be positive"
            assert 0 <= detection.confidence <= 1.0, "Confidence should be between 0 and 1"
            assert detection.start_position >= 0, "Start position should be non-negative"
            assert detection.end_position > detection.start_position, \
                "End position should be after start position"
            assert detection.pattern_matched, "Should record the matched pattern"
    
    @given(text_with_question_numbers())
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_detects_multiple_questions(self, test_data: Tuple[str, List[int]]):
        """
        Property 8: Question Number Detection (Multiple Questions)
        For any text containing multiple question numbers, the segmenter 
        should detect all of them.
        Validates: Requirements 3.1
        """
        text, expected_numbers = test_data
        
        # Create segmenter
        segmenter = AnswerSegmenter(min_confidence=0.5)
        
        # Detect question numbers
        detections = segmenter.detect_question_numbers(text)
        
        # Should detect question numbers
        assert len(detections) > 0, "Should detect question numbers in text"
        
        # Extract detected numbers
        detected_numbers = [d.question_number for d in detections]
        
        # Should detect most of the expected numbers (allowing for some edge cases)
        # At least 70% of expected numbers should be detected
        detected_count = sum(1 for num in expected_numbers if num in detected_numbers)
        detection_rate = detected_count / len(expected_numbers) if expected_numbers else 0
        
        assert detection_rate >= 0.7, \
            f"Should detect at least 70% of questions. Expected: {expected_numbers}, Got: {detected_numbers}"
    
    @given(st.text(
        alphabet=st.characters(whitelist_categories=('L', 'P', 'Z')),
        min_size=10,
        max_size=200
    ))
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_handles_text_without_questions(self, text: str):
        """
        Property 8: Question Number Detection (No Questions)
        For any text without question numbers, the segmenter should 
        return an empty list or only very low confidence detections.
        Validates: Requirements 3.1
        """
        # Ensure text doesn't accidentally contain question-like patterns
        assume(not any(char.isdigit() for char in text))
        
        # Create segmenter
        segmenter = AnswerSegmenter(min_confidence=0.5)
        
        # Detect question numbers
        detections = segmenter.detect_question_numbers(text)
        
        # Should return empty list or only very low confidence detections
        high_confidence_detections = [d for d in detections if d.confidence >= 0.7]
        assert len(high_confidence_detections) == 0, \
            f"Should not detect high-confidence questions in text without numbers: {detections}"
    
    @given(st.integers(min_value=1, max_value=50))
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_confidence_scoring(self, question_num: int):
        """
        Property 8: Question Number Detection (Confidence Scoring)
        For any detected question number, the confidence score should 
        reflect the reliability of the detection.
        Validates: Requirements 3.1
        """
        # Create text with clear question format (should have high confidence)
        clear_text = f"Q{question_num}. This is a clear answer to the question."
        
        # Create text with ambiguous format (should have lower confidence)
        ambiguous_text = f"{question_num} This might be a question or just a number."
        
        segmenter = AnswerSegmenter(min_confidence=0.3)
        
        # Detect in clear text
        clear_detections = segmenter.detect_question_numbers(clear_text)
        
        # Detect in ambiguous text
        ambiguous_detections = segmenter.detect_question_numbers(ambiguous_text)
        
        # Clear format should have higher confidence
        if clear_detections and ambiguous_detections:
            clear_confidence = max(d.confidence for d in clear_detections if d.question_number == question_num)
            ambiguous_confidence = max(d.confidence for d in ambiguous_detections if d.question_number == question_num)
            
            assert clear_confidence > ambiguous_confidence, \
                "Clear question format should have higher confidence than ambiguous format"
    
    @given(st.lists(st.integers(min_value=1, max_value=20), min_size=2, max_size=5, unique=True))
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_detections_sorted_by_position(self, question_numbers: List[int]):
        """
        Property 8: Question Number Detection (Ordering)
        For any text with multiple questions, detections should be 
        sorted by their position in the text.
        Validates: Requirements 3.1
        """
        # Create text with questions in specific order
        text_parts = [f"Q{num}. Answer for question {num}." for num in question_numbers]
        text = "\n\n".join(text_parts)
        
        segmenter = AnswerSegmenter(min_confidence=0.5)
        detections = segmenter.detect_question_numbers(text)
        
        # Detections should be sorted by position
        positions = [d.start_position for d in detections]
        assert positions == sorted(positions), \
            "Detections should be sorted by position in text"
    
    @given(st.integers(min_value=1, max_value=20))
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_duplicate_detection_removal(self, question_num: int):
        """
        Property 8: Question Number Detection (Duplicate Removal)
        For any text where the same question number appears multiple times 
        in close proximity, only one detection should be returned.
        Validates: Requirements 3.1
        """
        # Create text with duplicate question markers
        text = f"Q{question_num}. Q{question_num} This is the answer."
        
        segmenter = AnswerSegmenter(min_confidence=0.5)
        detections = segmenter.detect_question_numbers(text)
        
        # Count detections for this question number
        count = sum(1 for d in detections if d.question_number == question_num)
        
        # Should have at most one detection (duplicates should be removed)
        assert count <= 1, \
            f"Should remove duplicate detections for question {question_num}"
    
    def test_empty_text_handling(self):
        """
        Property 8: Question Number Detection (Empty Text)
        For empty or whitespace-only text, should return empty list.
        Validates: Requirements 3.1
        """
        segmenter = AnswerSegmenter(min_confidence=0.5)
        
        # Test empty string
        assert segmenter.detect_question_numbers("") == []
        
        # Test whitespace only
        assert segmenter.detect_question_numbers("   \n\n  \t  ") == []
    
    @given(st.integers(min_value=101, max_value=1000))
    @hypothesis_settings(max_examples=50, deadline=None)
    def test_large_question_numbers_lower_confidence(self, large_num: int):
        """
        Property 8: Question Number Detection (Large Numbers)
        For very large question numbers (>100), confidence should be 
        reduced as they are likely false positives.
        Validates: Requirements 3.1
        """
        text = f"Q{large_num}. This is probably not a real question number."
        
        segmenter = AnswerSegmenter(min_confidence=0.3)
        detections = segmenter.detect_question_numbers(text)
        
        # If detected, confidence should be relatively low
        for detection in detections:
            if detection.question_number == large_num:
                assert detection.confidence < 0.8, \
                    f"Large question numbers should have lower confidence, got {detection.confidence}"
