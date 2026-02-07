"""
Evaluation service for semantic similarity-based answer evaluation
"""
from typing import Dict, List, Tuple, Optional
import logging
from sentence_transformers import SentenceTransformer
import numpy as np
from app.services.explanation_service import get_explanation_generator

logger = logging.getLogger(__name__)


class KeyPointScore:
    """Data class for key point evaluation results"""
    
    def __init__(self, key_point_id: str, description: str, max_marks: int, 
                 similarity_score: float, marks_awarded: int, matched_text: str = ""):
        self.key_point_id = key_point_id
        self.description = description
        self.max_marks = max_marks
        self.similarity_score = similarity_score
        self.marks_awarded = marks_awarded
        self.matched_text = matched_text
    
    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization"""
        return {
            "key_point_id": self.key_point_id,
            "description": self.description,
            "max_marks": self.max_marks,
            "similarity_score": self.similarity_score,
            "marks_awarded": self.marks_awarded,
            "matched_text": self.matched_text
        }


class EvaluationResult:
    """Data class for question evaluation results"""
    
    def __init__(self, question_id: str, question_number: int, 
                 total_marks: int, max_marks: int, 
                 key_point_scores: List[KeyPointScore]):
        self.question_id = question_id
        self.question_number = question_number
        self.total_marks = total_marks
        self.max_marks = max_marks
        self.key_point_scores = key_point_scores
    
    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization"""
        return {
            "question_id": self.question_id,
            "question_number": self.question_number,
            "total_marks": self.total_marks,
            "max_marks": self.max_marks,
            "key_point_scores": [kp.to_dict() for kp in self.key_point_scores]
        }


class AnswerSheetEvaluation:
    """Data class for complete answer sheet evaluation results"""
    
    def __init__(self, answer_sheet_id: str, rubric_id: str,
                 question_results: List[EvaluationResult]):
        self.answer_sheet_id = answer_sheet_id
        self.rubric_id = rubric_id
        self.question_results = question_results
        
        # Calculate aggregated totals
        self.total_marks = sum(qr.total_marks for qr in question_results)
        self.max_marks = sum(qr.max_marks for qr in question_results)
    
    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization"""
        return {
            "answer_sheet_id": self.answer_sheet_id,
            "rubric_id": self.rubric_id,
            "total_marks": self.total_marks,
            "max_marks": self.max_marks,
            "question_results": [qr.to_dict() for qr in self.question_results]
        }


class EvaluationService:
    """Service for evaluating student answers using semantic similarity"""
    
    def __init__(self, model_name: str = 'all-MiniLM-L6-v2'):
        """
        Initialize the evaluation service with Sentence-BERT model
        
        Args:
            model_name: Name of the pre-trained Sentence-BERT model
        """
        self.model_name = model_name
        self._model = None
        logger.info(f"Initializing EvaluationService with model: {model_name}")
    
    @property
    def model(self) -> SentenceTransformer:
        """Lazy load the Sentence-BERT model"""
        if self._model is None:
            logger.info(f"Loading Sentence-BERT model: {self.model_name}")
            self._model = SentenceTransformer(self.model_name)
            logger.info("Model loaded successfully")
        return self._model
    
    def generate_embedding(self, text: str) -> np.ndarray:
        """
        Generate sentence embedding for the given text
        
        Args:
            text: Input text to encode
            
        Returns:
            Numpy array containing the embedding vector
        """
        if not text or not text.strip():
            logger.warning("Empty text provided for embedding generation")
            return np.zeros(self.model.get_sentence_embedding_dimension())
        
        embedding = self.model.encode(text, convert_to_numpy=True)
        return embedding
    
    def calculate_similarity(self, text1: str, text2: str) -> float:
        """
        Calculate cosine similarity between two texts
        
        Args:
            text1: First text
            text2: Second text
            
        Returns:
            Similarity score between 0 and 1
        """
        # Handle empty texts
        if not text1 or not text1.strip() or not text2 or not text2.strip():
            logger.warning("Empty text provided for similarity calculation")
            return 0.0
        
        # Generate embeddings
        embedding1 = self.generate_embedding(text1)
        embedding2 = self.generate_embedding(text2)
        
        # Calculate cosine similarity
        similarity = self._cosine_similarity(embedding1, embedding2)
        
        # Ensure similarity is between 0 and 1
        similarity = max(0.0, min(1.0, float(similarity)))
        
        logger.debug(f"Similarity calculated: {similarity:.4f}")
        return similarity
    
    def _cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """
        Calculate cosine similarity between two vectors
        
        Args:
            vec1: First vector
            vec2: Second vector
            
        Returns:
            Cosine similarity score
        """
        # Handle zero vectors
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        # Calculate cosine similarity
        similarity = np.dot(vec1, vec2) / (norm1 * norm2)
        return float(similarity)
    
    def calculate_marks_from_similarity(self, similarity: float, max_marks: int) -> int:
        """
        Calculate marks based on similarity score using threshold-based marking
        
        Marking scheme:
        - Similarity >= 0.8: Full marks
        - Similarity 0.6-0.8: Partial marks (proportional)
        - Similarity < 0.6: Zero marks
        
        Args:
            similarity: Similarity score between 0 and 1
            max_marks: Maximum marks available
            
        Returns:
            Marks awarded (integer)
        """
        if similarity >= 0.8:
            # Full marks for high similarity
            return max_marks
        elif similarity >= 0.6:
            # Proportional marks for medium similarity
            # Linear interpolation between 0.6 and 0.8
            proportion = (similarity - 0.6) / (0.8 - 0.6)
            marks = int(proportion * max_marks)
            # Ensure at least 1 mark if similarity is above threshold
            return max(1, marks) if max_marks > 0 else 0
        else:
            # Zero marks for low similarity
            return 0
    
    def evaluate_answer_against_keypoints(self, student_answer: str, 
                                         key_points: List[Dict]) -> List[KeyPointScore]:
        """
        Evaluate a student answer against multiple key points
        
        Args:
            student_answer: The student's answer text
            key_points: List of key point dictionaries with 'id', 'description', and 'marks'
            
        Returns:
            List of KeyPointScore objects
        """
        key_point_scores = []
        explanation_gen = get_explanation_generator()
        
        for kp in key_points:
            kp_id = kp.get('id', '')
            description = kp.get('description', '')
            max_marks = kp.get('marks', 0)
            
            # Calculate similarity between answer and key point
            similarity = self.calculate_similarity(student_answer, description)
            
            # Calculate marks based on similarity
            marks_awarded = self.calculate_marks_from_similarity(similarity, max_marks)
            
            # Highlight matched text using explanation generator
            matched_text = explanation_gen.highlight_matched_text(
                student_answer, description, similarity
            )
            
            # Create key point score
            kp_score = KeyPointScore(
                key_point_id=kp_id,
                description=description,
                max_marks=max_marks,
                similarity_score=similarity,
                marks_awarded=marks_awarded,
                matched_text=matched_text
            )
            
            key_point_scores.append(kp_score)
            
            logger.debug(f"Key point '{description[:50]}...': similarity={similarity:.4f}, marks={marks_awarded}/{max_marks}")
        
        return key_point_scores
    
    def evaluate_question(self, question_id: str, question_number: int,
                         student_answer: str, key_points: List[Dict],
                         max_marks: int) -> EvaluationResult:
        """
        Evaluate a complete question with all its key points
        
        Args:
            question_id: Unique identifier for the question
            question_number: Question number
            student_answer: The student's answer text
            key_points: List of key point dictionaries
            max_marks: Maximum marks for the question
            
        Returns:
            EvaluationResult object
        """
        # Evaluate against all key points
        key_point_scores = self.evaluate_answer_against_keypoints(student_answer, key_points)
        
        # Calculate total marks
        total_marks = sum(kp.marks_awarded for kp in key_point_scores)
        
        # Ensure total doesn't exceed max marks
        total_marks = min(total_marks, max_marks)
        
        result = EvaluationResult(
            question_id=question_id,
            question_number=question_number,
            total_marks=total_marks,
            max_marks=max_marks,
            key_point_scores=key_point_scores
        )
        
        logger.info(f"Question {question_number} evaluated: {total_marks}/{max_marks} marks")
        
        return result
    
    def evaluate_answer_sheet(self, answer_sheet_id: str, rubric_id: str,
                              segmented_answers: Dict[int, str],
                              questions: List[Dict]) -> AnswerSheetEvaluation:
        """
        Evaluate a complete answer sheet against a rubric
        
        Args:
            answer_sheet_id: Unique identifier for the answer sheet
            rubric_id: Unique identifier for the rubric
            segmented_answers: Dictionary mapping question numbers to student answers
            questions: List of question dictionaries with 'id', 'question_number', 'max_marks', and 'key_points'
            
        Returns:
            AnswerSheetEvaluation object with aggregated results
        """
        question_results = []
        
        for question in questions:
            question_id = question.get('id', '')
            question_number = question.get('question_number', 0)
            max_marks = question.get('max_marks', 0)
            key_points = question.get('key_points', [])
            
            # Get student answer for this question
            student_answer = segmented_answers.get(question_number, "")
            
            # Evaluate the question
            result = self.evaluate_question(
                question_id=question_id,
                question_number=question_number,
                student_answer=student_answer,
                key_points=key_points,
                max_marks=max_marks
            )
            
            question_results.append(result)
        
        # Create aggregated evaluation
        evaluation = AnswerSheetEvaluation(
            answer_sheet_id=answer_sheet_id,
            rubric_id=rubric_id,
            question_results=question_results
        )
        
        logger.info(f"Answer sheet {answer_sheet_id} evaluated: {evaluation.total_marks}/{evaluation.max_marks} marks")
        
        return evaluation


# Global instance for reuse
_evaluation_service = None


def get_evaluation_service() -> EvaluationService:
    """Get or create the global evaluation service instance"""
    global _evaluation_service
    if _evaluation_service is None:
        _evaluation_service = EvaluationService()
    return _evaluation_service
