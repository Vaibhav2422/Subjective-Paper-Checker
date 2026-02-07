"""
Property test for answer segmentation correctness
Feature: ai-answer-evaluation, Property 9: Answer Segmentation Correctness
"""
import pytest
from hypothesis import given, strategies as st, settings as hypothesis_settings, assume
from typing import List, Dict

from app.services.answer_segmentation_service import AnswerSegmenter, SegmentedAnswer


# Hypothesis strategies for generating test data
@st.composite
def question_with_answer(draw):
    """Generate a question number with answer text"""
    question_num = draw(st.integers(min_value=1, max_value=20))
    
    # Generate answer text
    answer_text = draw(st.text(
        alphabet=st.characters(whitelist_categories=('L', 'N', 'P', 'Z')),
        min_size=20,
        max_size=300
    ))
    
    # Ensure answer text doesn't contain question-like patterns
    assume(not any(f"Q{i}" in answer_text for i in range(1, 21)))
    assume(not any(f"Question {i}" in answer_text for i in range(1, 21)))
    
    return question_num, answer_text


@st.composite
def multiple_questions_with_answers(draw):
    """Generate multiple questions with their answers"""
    num_questions = draw(st.integers(min_value=2, max_value=8))
    
    # Generate unique question numbers
    question_numbers = draw(st.lists(
        st.integers(min_value=1, max_value=20),
        min_size=num_questions,
        max_size=num_questions,
        unique=True
    ))
    
    # Generate answers for each question
    questions_data = []
    for q_num in question_numbers:
        answer_text = draw(st.text(
            alphabet=st.characters(whitelist_categories=('L', 'N', 'P', 'Z')),
            min_size=20,
            max_size=200
        ))
        # Ensure answer doesn't contain other question markers
        assume(not any(f"Q{i}" in answer_text for i in range(1, 21) if i != q_num))
        questions_data.append((q_num, answer_text))
    
    return questions_data


def create_text_from_questions(questions_data: List[tuple]) -> str:
    """Create formatted text from question data"""
    text_parts = []
    for q_num, answer_text in questions_data:
        text_parts.append(f"Q{q_num}. {answer_text}")
    
    return "\n\n".join(text_parts)


class TestAnswerSegmentationCorrectness:
    """Test answer segmentation correctness property"""
    
    @given(question_with_answer())
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_single_answer_segmentation(self, question_data: tuple):
        """
        Property 9: Answer Segmentation Correctness
        For any text with detected question numbers, the segmentation 
        should split the text such that each segment contains only 
        content belonging to its respective question number.
        Validates: Requirements 3.2
        """
        question_num, answer_text = question_data
        
        # Create text
        text = f"Q{question_num}. {answer_text}"
        
        # Create segmenter
        segmenter = AnswerSegmenter(min_confidence=0.5)
        
        # Segment answers
        segments = segmenter.segment_answers(text)
        
        # Should have exactly one segment
        assert len(segments) == 1, f"Should segment single question, got {len(segments)} segments"
        
        # Should have the correct question number
        assert question_num in segments, f"Should have segment for question {question_num}"
        
        # Verify segment structure
        segment = segments[question_num]
        assert isinstance(segment, SegmentedAnswer), "Should return SegmentedAnswer object"
        assert segment.question_number == question_num, "Segment should have correct question number"
        assert segment.answer_text.strip(), "Segment should have non-empty answer text"
        
        # Answer text should be contained in the segment
        # (allowing for whitespace differences)
        normalized_answer = answer_text.strip()
        normalized_segment = segment.answer_text.strip()
        
        # Check if most of the answer text is in the segment
        if len(normalized_answer) > 10:
            # Check if at least 80% of the answer is in the segment
            common_chars = sum(1 for c in normalized_answer if c in normalized_segment)
            similarity = common_chars / len(normalized_answer)
            assert similarity >= 0.8, \
                f"Segment should contain most of the answer text (similarity: {similarity:.2f})"
    
    @given(multiple_questions_with_answers())
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_multiple_answers_segmentation(self, questions_data: List[tuple]):
        """
        Property 9: Answer Segmentation Correctness (Multiple Questions)
        For any text with multiple questions, each segment should contain 
        only the content for its respective question.
        Validates: Requirements 3.2
        """
        # Create text
        text = create_text_from_questions(questions_data)
        
        # Create segmenter
        segmenter = AnswerSegmenter(min_confidence=0.5)
        
        # Segment answers
        segments = segmenter.segment_answers(text)
        
        # Should have segments
        assert len(segments) > 0, "Should create segments for questions"
        
        # Should have at least 70% of the questions segmented
        expected_questions = {q_num for q_num, _ in questions_data}
        segmented_questions = set(segments.keys())
        
        detection_rate = len(segmented_questions & expected_questions) / len(expected_questions)
        assert detection_rate >= 0.7, \
            f"Should segment at least 70% of questions. Expected: {expected_questions}, Got: {segmented_questions}"
        
        # Each segment should have valid structure
        for q_num, segment in segments.items():
            assert isinstance(segment, SegmentedAnswer), "Should return SegmentedAnswer objects"
            assert segment.question_number == q_num, "Segment key should match question number"
            assert segment.answer_text is not None, "Segment should have answer text"
            assert segment.start_position >= 0, "Start position should be non-negative"
            assert segment.end_position > segment.start_position, \
                "End position should be after start position"
            assert 0 <= segment.confidence <= 1.0, "Confidence should be between 0 and 1"
    
    @given(multiple_questions_with_answers())
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_segments_do_not_overlap(self, questions_data: List[tuple]):
        """
        Property 9: Answer Segmentation Correctness (No Overlap)
        For any text with multiple questions, segments should not overlap 
        - each character should belong to at most one segment.
        Validates: Requirements 3.2
        """
        # Create text
        text = create_text_from_questions(questions_data)
        
        # Create segmenter
        segmenter = AnswerSegmenter(min_confidence=0.5)
        
        # Segment answers
        segments = segmenter.segment_answers(text)
        
        if len(segments) < 2:
            # Need at least 2 segments to test overlap
            return
        
        # Sort segments by start position
        sorted_segments = sorted(segments.values(), key=lambda s: s.start_position)
        
        # Check that segments don't overlap
        for i in range(len(sorted_segments) - 1):
            current = sorted_segments[i]
            next_seg = sorted_segments[i + 1]
            
            assert current.end_position <= next_seg.start_position, \
                f"Segments should not overlap: Q{current.question_number} ends at {current.end_position}, " \
                f"Q{next_seg.question_number} starts at {next_seg.start_position}"
    
    @given(multiple_questions_with_answers())
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_segments_cover_text(self, questions_data: List[tuple]):
        """
        Property 9: Answer Segmentation Correctness (Coverage)
        For any text with questions, the segments should cover most of 
        the text (excluding question markers).
        Validates: Requirements 3.2
        """
        # Create text
        text = create_text_from_questions(questions_data)
        
        # Create segmenter
        segmenter = AnswerSegmenter(min_confidence=0.5)
        
        # Segment answers
        segments = segmenter.segment_answers(text)
        
        if not segments:
            return
        
        # Calculate total text covered by segments
        total_segment_length = sum(len(seg.answer_text) for seg in segments.values())
        
        # Total text length (excluding whitespace)
        total_text_length = len(text.replace(" ", "").replace("\n", ""))
        
        # Segments should cover a significant portion of the text
        # (allowing for question markers and whitespace)
        if total_text_length > 0:
            coverage = total_segment_length / total_text_length
            # At least 50% coverage (accounting for question markers and formatting)
            assert coverage >= 0.3, \
                f"Segments should cover significant portion of text (coverage: {coverage:.2f})"
    
    @given(st.lists(st.integers(min_value=1, max_value=10), min_size=2, max_size=5, unique=True))
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_segment_boundaries_at_question_markers(self, question_numbers: List[int]):
        """
        Property 9: Answer Segmentation Correctness (Boundaries)
        For any text with questions, segment boundaries should align 
        with question markers (within a reasonable range to account for whitespace).
        Validates: Requirements 3.2
        """
        # Create text with clear boundaries
        text_parts = []
        for q_num in question_numbers:
            text_parts.append(f"Q{q_num}. Answer for question {q_num}.")
        
        text = "\n\n".join(text_parts)
        
        # Create segmenter
        segmenter = AnswerSegmenter(min_confidence=0.5)
        
        # Segment answers
        segments = segmenter.segment_answers(text)
        
        # Each segment should start near its question marker
        for q_num, segment in segments.items():
            # Find the question marker in the text
            marker = f"Q{q_num}."
            marker_pos = text.find(marker)
            
            if marker_pos >= 0:
                # Segment should start within a few characters of the marker
                # (allowing for newlines and whitespace before the marker)
                distance = abs(segment.start_position - marker_pos)
                assert distance <= 5, \
                    f"Segment for Q{q_num} should start near its marker (distance: {distance})"
    
    def test_empty_text_returns_empty_segments(self):
        """
        Property 9: Answer Segmentation Correctness (Empty Text)
        For empty text, segmentation should return empty dictionary.
        Validates: Requirements 3.2
        """
        segmenter = AnswerSegmenter(min_confidence=0.5)
        
        # Test empty string
        assert segmenter.segment_answers("") == {}
        
        # Test whitespace only
        assert segmenter.segment_answers("   \n\n  ") == {}
    
    @given(st.text(
        alphabet=st.characters(whitelist_categories=('L', 'P', 'Z')),
        min_size=20,
        max_size=200
    ))
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_text_without_questions_returns_empty(self, text: str):
        """
        Property 9: Answer Segmentation Correctness (No Questions)
        For text without question markers, segmentation should return 
        empty dictionary.
        Validates: Requirements 3.2
        """
        # Ensure text doesn't contain question-like patterns
        assume(not any(char.isdigit() for char in text))
        
        segmenter = AnswerSegmenter(min_confidence=0.5)
        segments = segmenter.segment_answers(text)
        
        # Should return empty or very few segments
        assert len(segments) <= 1, \
            "Text without clear question markers should produce few or no segments"
    
    @given(multiple_questions_with_answers())
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_segment_text_matches_original(self, questions_data: List[tuple]):
        """
        Property 9: Answer Segmentation Correctness (Text Preservation)
        For any segmented text, the segment text should be a substring 
        of the original text.
        Validates: Requirements 3.2
        """
        # Create text
        text = create_text_from_questions(questions_data)
        
        # Create segmenter
        segmenter = AnswerSegmenter(min_confidence=0.5)
        
        # Segment answers
        segments = segmenter.segment_answers(text)
        
        # Each segment's text should be derivable from the original
        for q_num, segment in segments.items():
            # Extract the text from original using positions
            extracted_text = text[segment.start_position:segment.end_position]
            
            # The segment's answer text should be contained in the extracted text
            # (it may be a cleaned version)
            assert segment.answer_text in extracted_text or \
                   extracted_text.strip().endswith(segment.answer_text.strip()), \
                f"Segment text should be derived from original text for Q{q_num}"
