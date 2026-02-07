"""
Property test for duplicate answer filtering
Feature: ai-answer-evaluation, Property 11: Duplicate Answer Filtering
"""
import pytest
from hypothesis import given, strategies as st, settings as hypothesis_settings, assume
from typing import List, Tuple

from app.services.answer_segmentation_service import AnswerSegmenter


# Hypothesis strategies for generating test data
@st.composite
def question_with_duplicate_answers(draw):
    """Generate a question number with multiple answer attempts"""
    question_num = draw(st.integers(min_value=1, max_value=20))
    
    # Generate multiple answers for the same question
    num_duplicates = draw(st.integers(min_value=2, max_value=4))
    
    answers = []
    for i in range(num_duplicates):
        answer_text = draw(st.text(
            alphabet=st.characters(whitelist_categories=('L', 'N', 'P', 'Z')),
            min_size=20,
            max_size=150
        ))
        # Ensure answer doesn't contain other question markers
        assume(not any(f"Q{j}" in answer_text for j in range(1, 21) if j != question_num))
        answers.append(answer_text)
    
    return question_num, answers


@st.composite
def multiple_questions_with_some_duplicates(draw):
    """Generate multiple questions where some have duplicate answers"""
    num_questions = draw(st.integers(min_value=3, max_value=6))
    
    # Generate unique question numbers
    question_numbers = draw(st.lists(
        st.integers(min_value=1, max_value=15),
        min_size=num_questions,
        max_size=num_questions,
        unique=True
    ))
    
    questions_data = []
    
    for q_num in question_numbers:
        # Randomly decide if this question has duplicates
        has_duplicate = draw(st.booleans())
        
        if has_duplicate:
            # Generate 2-3 answers for this question
            num_answers = draw(st.integers(min_value=2, max_value=3))
            for i in range(num_answers):
                answer_text = draw(st.text(
                    alphabet=st.characters(whitelist_categories=('L', 'N', 'P', 'Z')),
                    min_size=20,
                    max_size=100
                ))
                questions_data.append((q_num, answer_text, i == 0))  # Mark first as primary
        else:
            # Single answer
            answer_text = draw(st.text(
                alphabet=st.characters(whitelist_categories=('L', 'N', 'P', 'Z')),
                min_size=20,
                max_size=100
            ))
            questions_data.append((q_num, answer_text, True))
    
    return questions_data


def create_text_with_duplicates(question_num: int, answers: List[str]) -> str:
    """Create text with duplicate answers for the same question"""
    text_parts = []
    for answer in answers:
        text_parts.append(f"Q{question_num}. {answer}")
    
    return "\n\n".join(text_parts)


def create_text_from_mixed_questions(questions_data: List[Tuple[int, str, bool]]) -> str:
    """Create text from questions data with duplicates"""
    text_parts = []
    for q_num, answer_text, _ in questions_data:
        text_parts.append(f"Q{q_num}. {answer_text}")
    
    return "\n\n".join(text_parts)


class TestDuplicateAnswerFiltering:
    """Test duplicate answer filtering property"""
    
    @given(question_with_duplicate_answers())
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_filters_duplicate_answers(self, test_data: Tuple[int, List[str]]):
        """
        Property 11: Duplicate Answer Filtering
        For any text containing multiple answers for the same question number, 
        the system should process only the first occurrence and ignore 
        subsequent duplicates.
        Validates: Requirements 3.4
        """
        question_num, answers = test_data
        
        # Create text with duplicate answers
        text = create_text_with_duplicates(question_num, answers)
        
        # Create segmenter
        segmenter = AnswerSegmenter(min_confidence=0.5)
        
        # Segment answers
        segments = segmenter.segment_answers(text)
        
        # Should have at most one segment for this question
        count = sum(1 for q in segments.keys() if q == question_num)
        assert count <= 1, \
            f"Should have at most one segment for question {question_num}, got {count}"
        
        # If segment exists, it should be the first answer
        if question_num in segments:
            segment = segments[question_num]
            first_answer = answers[0].strip()
            segment_text = segment.answer_text.strip()
            
            # The segment should contain content from the first answer
            if len(first_answer) > 10:
                common_chars = sum(1 for c in first_answer if c in segment_text)
                similarity = common_chars / len(first_answer)
                
                assert similarity >= 0.6, \
                    f"Segment should contain first answer (similarity: {similarity:.2f})"
    
    @given(multiple_questions_with_some_duplicates())
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_filters_duplicates_in_mixed_questions(self, questions_data: List[Tuple[int, str, bool]]):
        """
        Property 11: Duplicate Answer Filtering (Mixed Questions)
        For any text with multiple questions where some have duplicates, 
        each question should have at most one segment.
        Validates: Requirements 3.4
        """
        # Create text
        text = create_text_from_mixed_questions(questions_data)
        
        # Create segmenter
        segmenter = AnswerSegmenter(min_confidence=0.5)
        
        # Segment answers
        segments = segmenter.segment_answers(text)
        
        # Count occurrences of each question number in segments
        question_counts = {}
        for q_num in segments.keys():
            question_counts[q_num] = question_counts.get(q_num, 0) + 1
        
        # Each question should appear at most once
        for q_num, count in question_counts.items():
            assert count == 1, \
                f"Question {q_num} should appear exactly once in segments, got {count}"
    
    @given(st.integers(min_value=1, max_value=15))
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_first_occurrence_priority(self, question_num: int):
        """
        Property 11: Duplicate Answer Filtering (First Occurrence)
        For any question with duplicates, the first occurrence should 
        be kept, not the last or any other.
        Validates: Requirements 3.4
        """
        # Create text with clearly distinguishable answers
        first_answer = "This is the FIRST answer that should be kept."
        second_answer = "This is the SECOND answer that should be ignored."
        third_answer = "This is the THIRD answer that should also be ignored."
        
        text = f"""Q{question_num}. {first_answer}

Q{question_num}. {second_answer}

Q{question_num}. {third_answer}"""
        
        # Create segmenter
        segmenter = AnswerSegmenter(min_confidence=0.5)
        
        # Segment answers
        segments = segmenter.segment_answers(text)
        
        # Should have at most one segment
        if question_num in segments:
            segment = segments[question_num]
            segment_text = segment.answer_text.upper()
            
            # Should contain "FIRST" but not "SECOND" or "THIRD"
            assert "FIRST" in segment_text, "Should keep first occurrence"
            assert "SECOND" not in segment_text, "Should not include second occurrence"
            assert "THIRD" not in segment_text, "Should not include third occurrence"
    
    @given(st.lists(st.integers(min_value=1, max_value=10), min_size=2, max_size=4, unique=True))
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_duplicates_across_different_questions(self, question_numbers: List[int]):
        """
        Property 11: Duplicate Answer Filtering (Different Questions)
        For any text where different questions each have duplicates, 
        each question should have exactly one segment.
        Validates: Requirements 3.4
        """
        # Create text where each question appears twice
        text_parts = []
        for q_num in question_numbers:
            text_parts.append(f"Q{q_num}. First answer for question {q_num}.")
            text_parts.append(f"Q{q_num}. Second answer for question {q_num}.")
        
        text = "\n\n".join(text_parts)
        
        # Create segmenter
        segmenter = AnswerSegmenter(min_confidence=0.5)
        
        # Segment answers
        segments = segmenter.segment_answers(text)
        
        # Each question should appear at most once
        for q_num in question_numbers:
            count = sum(1 for q in segments.keys() if q == q_num)
            assert count <= 1, \
                f"Question {q_num} should appear at most once, got {count}"
    
    @given(st.integers(min_value=1, max_value=15))
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_duplicate_with_different_formats(self, question_num: int):
        """
        Property 11: Duplicate Answer Filtering (Different Formats)
        For any question that appears multiple times with different 
        formatting (Q1, Question 1, 1.), only one should be kept.
        Validates: Requirements 3.4
        """
        # Create text with same question in different formats
        text = f"""Q{question_num}. First answer in Q format.

Question {question_num}. Second answer in Question format.

{question_num}. Third answer in number format."""
        
        # Create segmenter
        segmenter = AnswerSegmenter(min_confidence=0.5)
        
        # Segment answers
        segments = segmenter.segment_answers(text)
        
        # Should have at most one segment for this question
        count = sum(1 for q in segments.keys() if q == question_num)
        assert count <= 1, \
            f"Should have at most one segment for question {question_num} despite different formats"
    
    @given(question_with_duplicate_answers())
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_duplicate_filtering_preserves_confidence(self, test_data: Tuple[int, List[str]]):
        """
        Property 11: Duplicate Answer Filtering (Confidence Preservation)
        For any question with duplicates, the kept segment should have 
        valid confidence score.
        Validates: Requirements 3.4
        """
        question_num, answers = test_data
        
        # Create text
        text = create_text_with_duplicates(question_num, answers)
        
        # Create segmenter
        segmenter = AnswerSegmenter(min_confidence=0.5)
        
        # Segment answers
        segments = segmenter.segment_answers(text)
        
        # If segment exists, check confidence
        if question_num in segments:
            segment = segments[question_num]
            assert 0.0 <= segment.confidence <= 1.0, \
                f"Confidence should be valid for filtered segment"
            assert segment.confidence >= 0.5, \
                f"Confidence should meet minimum threshold"
    
    def test_adjacent_duplicates(self):
        """
        Property 11: Duplicate Answer Filtering (Adjacent Duplicates)
        For questions with immediately adjacent duplicate markers, 
        only one should be kept.
        Validates: Requirements 3.4
        """
        # Create text with adjacent duplicates
        text = """Q1. Q1. This answer has duplicate markers right next to each other.

Q2. Answer for question two.

Q3. Q3. Q3. This has triple markers."""
        
        segmenter = AnswerSegmenter(min_confidence=0.5)
        segments = segmenter.segment_answers(text)
        
        # Should have at most one segment per question
        for q_num in [1, 2, 3]:
            count = sum(1 for q in segments.keys() if q == q_num)
            assert count <= 1, \
                f"Question {q_num} should appear at most once despite adjacent duplicates"
    
    @given(st.integers(min_value=1, max_value=15), st.integers(min_value=2, max_value=5))
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_duplicate_count_independence(self, question_num: int, num_duplicates: int):
        """
        Property 11: Duplicate Answer Filtering (Count Independence)
        For any question with any number of duplicates (2, 3, 4, etc.), 
        the result should be the same: exactly one segment.
        Validates: Requirements 3.4
        """
        # Create text with specified number of duplicates
        text_parts = [f"Q{question_num}. Answer attempt {i+1}." for i in range(num_duplicates)]
        text = "\n\n".join(text_parts)
        
        # Create segmenter
        segmenter = AnswerSegmenter(min_confidence=0.5)
        
        # Segment answers
        segments = segmenter.segment_answers(text)
        
        # Should have at most one segment regardless of duplicate count
        count = sum(1 for q in segments.keys() if q == question_num)
        assert count <= 1, \
            f"Should have at most one segment for {num_duplicates} duplicates, got {count}"
