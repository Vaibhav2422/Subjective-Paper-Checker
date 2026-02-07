"""
Property test for unordered answer handling
Feature: ai-answer-evaluation, Property 10: Unordered Answer Handling
"""
import pytest
from hypothesis import given, strategies as st, settings as hypothesis_settings, assume
from typing import List, Tuple
import random

from app.services.answer_segmentation_service import AnswerSegmenter


# Hypothesis strategies for generating test data
@st.composite
def unordered_questions_with_answers(draw):
    """Generate questions in non-sequential order"""
    num_questions = draw(st.integers(min_value=3, max_value=8))
    
    # Generate unique question numbers
    question_numbers = draw(st.lists(
        st.integers(min_value=1, max_value=20),
        min_size=num_questions,
        max_size=num_questions,
        unique=True
    ))
    
    # Shuffle to ensure non-sequential order
    shuffled_numbers = question_numbers.copy()
    random.shuffle(shuffled_numbers)
    
    # Ensure it's actually different from sorted order
    assume(shuffled_numbers != sorted(shuffled_numbers))
    
    # Generate answers for each question
    questions_data = []
    for q_num in shuffled_numbers:
        answer_text = draw(st.text(
            alphabet=st.characters(whitelist_categories=('L', 'N', 'P', 'Z')),
            min_size=20,
            max_size=150
        ))
        # Ensure answer doesn't contain other question markers
        assume(not any(f"Q{i}" in answer_text for i in range(1, 21) if i != q_num))
        questions_data.append((q_num, answer_text))
    
    return questions_data


@st.composite
def reverse_order_questions(draw):
    """Generate questions in reverse order"""
    num_questions = draw(st.integers(min_value=3, max_value=6))
    
    # Generate sequential question numbers
    start_num = draw(st.integers(min_value=1, max_value=10))
    question_numbers = list(range(start_num, start_num + num_questions))
    
    # Reverse the order
    question_numbers.reverse()
    
    # Generate answers
    questions_data = []
    for q_num in question_numbers:
        answer_text = draw(st.text(
            alphabet=st.characters(whitelist_categories=('L', 'N', 'P', 'Z')),
            min_size=20,
            max_size=150
        ))
        questions_data.append((q_num, answer_text))
    
    return questions_data


def create_text_from_questions(questions_data: List[Tuple[int, str]]) -> str:
    """Create formatted text from question data"""
    text_parts = []
    for q_num, answer_text in questions_data:
        text_parts.append(f"Q{q_num}. {answer_text}")
    
    return "\n\n".join(text_parts)


class TestUnorderedAnswerHandling:
    """Test unordered answer handling property"""
    
    @given(unordered_questions_with_answers())
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_handles_unordered_questions(self, questions_data: List[Tuple[int, str]]):
        """
        Property 10: Unordered Answer Handling
        For any text where answers appear in non-sequential question order, 
        the segmentation should still correctly associate each answer with 
        its proper question number.
        Validates: Requirements 3.3
        """
        # Create text with unordered questions
        text = create_text_from_questions(questions_data)
        
        # Create segmenter
        segmenter = AnswerSegmenter(min_confidence=0.5)
        
        # Segment answers
        segments = segmenter.segment_answers(text)
        
        # Should detect segments
        assert len(segments) > 0, "Should detect segments in unordered text"
        
        # Each question should be correctly identified
        expected_questions = {q_num for q_num, _ in questions_data}
        detected_questions = set(segments.keys())
        
        # Should detect at least 70% of questions
        detection_rate = len(detected_questions & expected_questions) / len(expected_questions)
        assert detection_rate >= 0.7, \
            f"Should detect at least 70% of unordered questions. " \
            f"Expected: {expected_questions}, Got: {detected_questions}"
        
        # Each detected segment should have the correct question number
        for q_num in detected_questions:
            segment = segments[q_num]
            assert segment.question_number == q_num, \
                f"Segment should have correct question number: {q_num}"
    
    @given(reverse_order_questions())
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_handles_reverse_order_questions(self, questions_data: List[Tuple[int, str]]):
        """
        Property 10: Unordered Answer Handling (Reverse Order)
        For any text where questions appear in reverse order (e.g., Q3, Q2, Q1), 
        the segmentation should correctly identify each question.
        Validates: Requirements 3.3
        """
        # Create text with reverse order questions
        text = create_text_from_questions(questions_data)
        
        # Create segmenter
        segmenter = AnswerSegmenter(min_confidence=0.5)
        
        # Segment answers
        segments = segmenter.segment_answers(text)
        
        # Should detect all questions
        expected_questions = {q_num for q_num, _ in questions_data}
        detected_questions = set(segments.keys())
        
        # Should detect at least 80% of questions (reverse order is clear)
        detection_rate = len(detected_questions & expected_questions) / len(expected_questions)
        assert detection_rate >= 0.8, \
            f"Should detect most reverse-ordered questions. " \
            f"Expected: {expected_questions}, Got: {detected_questions}"
    
    @given(unordered_questions_with_answers())
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_unordered_segments_have_correct_content(self, questions_data: List[Tuple[int, str]]):
        """
        Property 10: Unordered Answer Handling (Content Correctness)
        For any unordered text, each segment should contain the answer 
        for its respective question, not mixed content.
        Validates: Requirements 3.3
        """
        # Create text
        text = create_text_from_questions(questions_data)
        
        # Create segmenter
        segmenter = AnswerSegmenter(min_confidence=0.5)
        
        # Segment answers
        segments = segmenter.segment_answers(text)
        
        # Create a mapping of expected answers
        expected_answers = {q_num: answer for q_num, answer in questions_data}
        
        # Check each segment has content from its question
        for q_num, segment in segments.items():
            if q_num in expected_answers:
                expected_answer = expected_answers[q_num].strip()
                segment_text = segment.answer_text.strip()
                
                # Check if the segment contains significant portion of expected answer
                if len(expected_answer) > 10:
                    # At least 60% of expected answer should be in segment
                    common_chars = sum(1 for c in expected_answer if c in segment_text)
                    similarity = common_chars / len(expected_answer)
                    
                    assert similarity >= 0.6, \
                        f"Segment for Q{q_num} should contain its answer content (similarity: {similarity:.2f})"
    
    @given(st.lists(st.integers(min_value=1, max_value=15), min_size=3, max_size=6, unique=True))
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_unordered_segments_maintain_position_order(self, question_numbers: List[int]):
        """
        Property 10: Unordered Answer Handling (Position Order)
        For any unordered questions, segments should maintain their 
        position order in the text (even if question numbers are not sequential).
        Validates: Requirements 3.3
        """
        # Shuffle question numbers
        shuffled = question_numbers.copy()
        random.shuffle(shuffled)
        
        # Create text
        text_parts = [f"Q{q_num}. Answer for question {q_num}." for q_num in shuffled]
        text = "\n\n".join(text_parts)
        
        # Create segmenter
        segmenter = AnswerSegmenter(min_confidence=0.5)
        
        # Segment answers
        segments = segmenter.segment_answers(text)
        
        if len(segments) < 2:
            return
        
        # Sort segments by position
        sorted_by_position = sorted(segments.values(), key=lambda s: s.start_position)
        
        # The order of question numbers in sorted segments should match 
        # the order they appear in the shuffled list
        detected_order = [seg.question_number for seg in sorted_by_position]
        
        # Find the order in which detected questions appear in shuffled list
        expected_order = [q for q in shuffled if q in detected_order]
        
        # The detected order should match the expected order
        assert detected_order == expected_order, \
            f"Segment position order should match text order. " \
            f"Expected: {expected_order}, Got: {detected_order}"
    
    @given(st.lists(st.integers(min_value=1, max_value=20), min_size=3, max_size=6, unique=True))
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_gaps_in_question_numbers(self, question_numbers: List[int]):
        """
        Property 10: Unordered Answer Handling (Gaps)
        For any text with non-consecutive question numbers (e.g., Q1, Q5, Q8), 
        the segmentation should still work correctly.
        Validates: Requirements 3.3
        """
        # Ensure there are gaps
        question_numbers = sorted(question_numbers)
        assume(max(question_numbers) - min(question_numbers) > len(question_numbers))
        
        # Create text
        text_parts = [f"Q{q_num}. Answer for question {q_num}." for q_num in question_numbers]
        text = "\n\n".join(text_parts)
        
        # Create segmenter
        segmenter = AnswerSegmenter(min_confidence=0.5)
        
        # Segment answers
        segments = segmenter.segment_answers(text)
        
        # Should detect the questions
        detected_questions = set(segments.keys())
        expected_questions = set(question_numbers)
        
        # Should detect at least 70% of questions
        detection_rate = len(detected_questions & expected_questions) / len(expected_questions)
        assert detection_rate >= 0.7, \
            f"Should handle gaps in question numbers. " \
            f"Expected: {expected_questions}, Got: {detected_questions}"
    
    def test_mixed_sequential_and_unordered(self):
        """
        Property 10: Unordered Answer Handling (Mixed Order)
        For text with partially sequential and partially unordered questions, 
        segmentation should work correctly.
        Validates: Requirements 3.3
        """
        # Create text with mixed order: Q1, Q2, Q5, Q3, Q4
        text = """Q1. Answer for question one.
        
Q2. Answer for question two.

Q5. Answer for question five.

Q3. Answer for question three.

Q4. Answer for question four."""
        
        segmenter = AnswerSegmenter(min_confidence=0.5)
        segments = segmenter.segment_answers(text)
        
        # Should detect all 5 questions
        assert len(segments) >= 4, "Should detect most questions in mixed order"
        
        # Should have correct question numbers
        expected = {1, 2, 3, 4, 5}
        detected = set(segments.keys())
        
        # At least 80% should be detected
        detection_rate = len(detected & expected) / len(expected)
        assert detection_rate >= 0.8, \
            f"Should handle mixed order questions. Expected: {expected}, Got: {detected}"
    
    @given(unordered_questions_with_answers())
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_unordered_confidence_scores(self, questions_data: List[Tuple[int, str]]):
        """
        Property 10: Unordered Answer Handling (Confidence)
        For any unordered questions, confidence scores should still be valid.
        Validates: Requirements 3.3
        """
        # Create text
        text = create_text_from_questions(questions_data)
        
        # Create segmenter
        segmenter = AnswerSegmenter(min_confidence=0.5)
        
        # Segment answers
        segments = segmenter.segment_answers(text)
        
        # All segments should have valid confidence scores
        for q_num, segment in segments.items():
            assert 0.0 <= segment.confidence <= 1.0, \
                f"Confidence for Q{q_num} should be between 0 and 1, got {segment.confidence}"
            
            # Confidence should meet minimum threshold
            assert segment.confidence >= 0.5, \
                f"Confidence for Q{q_num} should meet minimum threshold"
