"""
Answer segmentation service for detecting question numbers and splitting answers
"""
import re
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class QuestionDetection:
    """Result of question number detection"""
    question_number: int
    start_position: int
    end_position: int
    confidence: float
    pattern_matched: str


@dataclass
class SegmentedAnswer:
    """A segmented answer with metadata"""
    question_number: int
    answer_text: str
    confidence: float
    start_position: int
    end_position: int


class AnswerSegmentationError(Exception):
    """Base exception for answer segmentation errors"""
    pass


class QuestionDetectionError(AnswerSegmentationError):
    """Exception raised when question detection fails"""
    pass


class AnswerSegmenter:
    """
    Handles detection of question numbers and segmentation of answers.
    Supports various question number formats and handles edge cases.
    """
    
    # Regex patterns for various question number formats
    # Ordered by specificity (most specific first)
    QUESTION_PATTERNS = [
        # Q1, Q2, Q.1, Q.2, Q 1, Q 2 (with optional colon, dot, or parenthesis)
        (r'(?:^|\n)\s*Q\.?\s*(\d+)\s*[:\.\)]*\s*', 0.95),
        # Question 1, Question 2 (with optional colon or dot)
        (r'(?:^|\n)\s*Question\s+(\d+)\s*[:\.\)]*\s*', 0.95),
        # 1., 2., 3. (number followed by dot)
        (r'(?:^|\n)\s*(\d+)\.\s+', 0.90),
        # (1), (2), (3) (number in parentheses)
        (r'(?:^|\n)\s*\((\d+)\)\s*', 0.85),
        # 1), 2), 3) (number followed by closing parenthesis)
        (r'(?:^|\n)\s*(\d+)\)\s+', 0.85),
        # [1], [2], [3] (number in square brackets)
        (r'(?:^|\n)\s*\[(\d+)\]\s*', 0.80),
        # 1:, 2:, 3: (number followed by colon)
        (r'(?:^|\n)\s*(\d+):\s+', 0.80),
        # Standalone numbers at start of line (lowest confidence)
        (r'(?:^|\n)\s*(\d+)\s+', 0.60),
    ]
    
    def __init__(self, min_confidence: float = 0.5):
        """
        Initialize the answer segmenter
        
        Args:
            min_confidence: Minimum confidence threshold for accepting detections
        """
        self.min_confidence = min_confidence
        self.compiled_patterns = [
            (re.compile(pattern, re.IGNORECASE | re.MULTILINE), confidence)
            for pattern, confidence in self.QUESTION_PATTERNS
        ]
    
    def detect_question_numbers(self, text: str) -> List[QuestionDetection]:
        """
        Detect question numbers in text using regex patterns
        
        Args:
            text: Input text containing answers
            
        Returns:
            List of QuestionDetection objects sorted by position
        """
        if not text or not text.strip():
            return []
        
        detections = []
        
        # Try each pattern
        for pattern, base_confidence in self.compiled_patterns:
            matches = pattern.finditer(text)
            
            for match in matches:
                try:
                    question_num = int(match.group(1))
                    start_pos = match.start()
                    end_pos = match.end()
                    
                    # Calculate confidence based on pattern and context
                    confidence = self._calculate_confidence(
                        text, match, base_confidence, question_num
                    )
                    
                    # Only add if confidence meets threshold
                    if confidence >= self.min_confidence:
                        detection = QuestionDetection(
                            question_number=question_num,
                            start_position=start_pos,
                            end_position=end_pos,
                            confidence=confidence,
                            pattern_matched=match.group(0)
                        )
                        detections.append(detection)
                
                except (ValueError, IndexError) as e:
                    logger.warning(f"Failed to parse question number from match: {e}")
                    continue
        
        # Remove duplicate detections (same position or overlapping)
        detections = self._remove_duplicate_detections(detections)
        
        # Sort by position
        detections.sort(key=lambda d: d.start_position)
        
        return detections
    
    def _calculate_confidence(
        self, 
        text: str, 
        match: re.Match, 
        base_confidence: float,
        question_num: int
    ) -> float:
        """
        Calculate confidence score for a question number detection
        
        Args:
            text: Full text
            match: Regex match object
            base_confidence: Base confidence from pattern
            question_num: Detected question number
            
        Returns:
            Adjusted confidence score
        """
        confidence = base_confidence
        
        # Boost confidence if at start of line
        if match.start() == 0 or (match.start() > 0 and text[match.start() - 1] == '\n'):
            confidence = min(confidence + 0.05, 1.0)
        
        # Boost confidence if followed by text (not just whitespace)
        remaining_text = text[match.end():match.end() + 50].strip()
        if len(remaining_text) > 10:
            confidence = min(confidence + 0.05, 1.0)
        
        # Reduce confidence for very large question numbers (likely false positive)
        if question_num > 100:
            confidence *= 0.5
        
        # Reduce confidence if question number is 0
        if question_num == 0:
            confidence *= 0.3
        
        return confidence
    
    def _remove_duplicate_detections(
        self, 
        detections: List[QuestionDetection]
    ) -> List[QuestionDetection]:
        """
        Remove duplicate or overlapping detections, keeping highest confidence
        
        Args:
            detections: List of detections
            
        Returns:
            Filtered list of detections
        """
        if not detections:
            return []
        
        # Sort by position, then by confidence (descending)
        sorted_detections = sorted(
            detections, 
            key=lambda d: (d.start_position, -d.confidence)
        )
        
        filtered = []
        last_end = -1
        
        for detection in sorted_detections:
            # Skip if overlaps with previous detection
            if detection.start_position < last_end:
                continue
            
            # Check if same question number at similar position
            is_duplicate = False
            for existing in filtered:
                if (existing.question_number == detection.question_number and
                    abs(existing.start_position - detection.start_position) < 10):
                    # Keep the one with higher confidence
                    if detection.confidence > existing.confidence:
                        filtered.remove(existing)
                    else:
                        is_duplicate = True
                    break
            
            if not is_duplicate:
                filtered.append(detection)
                last_end = detection.end_position
        
        return filtered
    
    def segment_answers(
        self, 
        text: str, 
        detections: Optional[List[QuestionDetection]] = None
    ) -> Dict[int, SegmentedAnswer]:
        """
        Segment text into answers based on question number detections
        
        Args:
            text: Input text containing answers
            detections: Optional pre-computed detections (will detect if not provided)
            
        Returns:
            Dictionary mapping question numbers to SegmentedAnswer objects
        """
        if not text or not text.strip():
            return {}
        
        # Detect question numbers if not provided
        if detections is None:
            detections = self.detect_question_numbers(text)
        
        if not detections:
            # No question numbers detected
            return {}
        
        segments = {}
        
        # Process each detection
        for i, detection in enumerate(detections):
            # Determine end position (start of next question or end of text)
            if i < len(detections) - 1:
                end_pos = detections[i + 1].start_position
            else:
                end_pos = len(text)
            
            # Extract answer text (excluding the question number marker)
            answer_text = text[detection.end_position:end_pos].strip()
            
            # Handle duplicates: keep only first occurrence
            if detection.question_number in segments:
                logger.info(
                    f"Duplicate answer for question {detection.question_number} detected. "
                    "Keeping first occurrence."
                )
                continue
            
            # Create segmented answer
            segment = SegmentedAnswer(
                question_number=detection.question_number,
                answer_text=answer_text,
                confidence=detection.confidence,
                start_position=detection.start_position,
                end_position=end_pos
            )
            
            segments[detection.question_number] = segment
        
        return segments
    
    def validate_segmentation(
        self, 
        segments: Dict[int, SegmentedAnswer]
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate the quality of segmentation
        
        Args:
            segments: Dictionary of segmented answers
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not segments:
            return False, "No question numbers detected in the text. Manual segmentation required."
        
        # Check for very low confidence segments
        low_confidence_questions = [
            q_num for q_num, seg in segments.items() 
            if seg.confidence < 0.6
        ]
        
        if low_confidence_questions:
            return False, (
                f"Low confidence detection for questions: {low_confidence_questions}. "
                "Manual review recommended."
            )
        
        # Check for empty answers
        empty_answers = [
            q_num for q_num, seg in segments.items() 
            if not seg.answer_text or len(seg.answer_text.strip()) < 5
        ]
        
        if empty_answers:
            logger.warning(f"Empty or very short answers detected for questions: {empty_answers}")
        
        # Check for sequential question numbers (warning only)
        question_numbers = sorted(segments.keys())
        if question_numbers:
            expected_sequence = list(range(1, max(question_numbers) + 1))
            missing_numbers = set(expected_sequence) - set(question_numbers)
            
            if missing_numbers:
                logger.warning(
                    f"Non-sequential question numbers detected. Missing: {sorted(missing_numbers)}"
                )
        
        return True, None
    
    def get_segmentation_confidence(
        self, 
        segments: Dict[int, SegmentedAnswer]
    ) -> float:
        """
        Calculate overall confidence score for segmentation
        
        Args:
            segments: Dictionary of segmented answers
            
        Returns:
            Overall confidence score (0-1)
        """
        if not segments:
            return 0.0
        
        # Average confidence of all segments
        avg_confidence = sum(seg.confidence for seg in segments.values()) / len(segments)
        
        # Penalize if question numbers are not sequential
        question_numbers = sorted(segments.keys())
        if question_numbers:
            expected_count = max(question_numbers)
            actual_count = len(question_numbers)
            sequence_score = actual_count / expected_count if expected_count > 0 else 0.0
        else:
            sequence_score = 0.0
        
        # Weighted combination
        overall_confidence = 0.7 * avg_confidence + 0.3 * sequence_score
        
        return overall_confidence


# Global instance for reuse
_answer_segmenter = None


def get_answer_segmenter() -> AnswerSegmenter:
    """Get or create the global answer segmenter instance"""
    global _answer_segmenter
    if _answer_segmenter is None:
        _answer_segmenter = AnswerSegmenter()
    return _answer_segmenter
