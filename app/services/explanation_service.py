"""
Explanation generation service for evaluation results
"""
from typing import List, Dict, Tuple, Optional
import logging
import re

logger = logging.getLogger(__name__)


class Explanation:
    """Data class for evaluation explanations"""
    
    def __init__(self, marks_breakdown: Dict[str, int], matched_concepts: List[str],
                 missing_concepts: List[str], improvement_suggestions: List[str],
                 similarity_scores: Dict[str, float]):
        self.marks_breakdown = marks_breakdown
        self.matched_concepts = matched_concepts
        self.missing_concepts = missing_concepts
        self.improvement_suggestions = improvement_suggestions
        self.similarity_scores = similarity_scores
    
    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization"""
        return {
            "marks_breakdown": self.marks_breakdown,
            "matched_concepts": self.matched_concepts,
            "missing_concepts": self.missing_concepts,
            "improvement_suggestions": self.improvement_suggestions,
            "similarity_scores": self.similarity_scores
        }


class ExplanationGenerator:
    """Service for generating detailed explanations for evaluation results"""
    
    def __init__(self):
        """Initialize the explanation generator"""
        logger.info("Initializing ExplanationGenerator")
    
    def generate_per_question_feedback(self, question_number: int, student_answer: str,
                                      key_point_scores: List[Dict], total_marks: int,
                                      max_marks: int) -> str:
        """
        Generate detailed feedback for a single question
        
        Args:
            question_number: The question number
            student_answer: The student's answer text
            key_point_scores: List of key point score dictionaries
            total_marks: Total marks awarded for this question
            max_marks: Maximum possible marks for this question
            
        Returns:
            Formatted feedback text for the question
        """
        feedback_parts = []
        
        # Question header
        feedback_parts.append(f"Question {question_number} Feedback")
        feedback_parts.append("=" * 50)
        feedback_parts.append("")
        
        # Score summary
        percentage = (total_marks / max_marks * 100) if max_marks > 0 else 0
        feedback_parts.append(f"Score: {total_marks}/{max_marks} ({percentage:.1f}%)")
        feedback_parts.append("")
        
        # Performance assessment
        if percentage >= 80:
            feedback_parts.append("Performance: Excellent")
        elif percentage >= 60:
            feedback_parts.append("Performance: Good")
        elif percentage >= 40:
            feedback_parts.append("Performance: Satisfactory")
        else:
            feedback_parts.append("Performance: Needs Improvement")
        feedback_parts.append("")
        
        # Detailed breakdown
        feedback_parts.append("Detailed Breakdown:")
        
        matched_points = []
        partially_matched_points = []
        missing_points = []
        
        for kp_score in key_point_scores:
            description = kp_score.get('description', '')
            marks_awarded = kp_score.get('marks_awarded', 0)
            max_kp_marks = kp_score.get('max_marks', 0)
            similarity = kp_score.get('similarity_score', 0.0)
            
            if marks_awarded == max_kp_marks:
                matched_points.append((description, marks_awarded, max_kp_marks, similarity))
            elif marks_awarded > 0:
                partially_matched_points.append((description, marks_awarded, max_kp_marks, similarity))
            else:
                missing_points.append((description, marks_awarded, max_kp_marks, similarity))
        
        # Fully matched points
        if matched_points:
            feedback_parts.append("")
            feedback_parts.append("✓ Fully Addressed Concepts:")
            for desc, awarded, max_m, sim in matched_points:
                feedback_parts.append(f"  • {desc[:80]}")
                feedback_parts.append(f"    Marks: {awarded}/{max_m} | Similarity: {sim:.2f}")
        
        # Partially matched points
        if partially_matched_points:
            feedback_parts.append("")
            feedback_parts.append("~ Partially Addressed Concepts:")
            for desc, awarded, max_m, sim in partially_matched_points:
                feedback_parts.append(f"  • {desc[:80]}")
                feedback_parts.append(f"    Marks: {awarded}/{max_m} | Similarity: {sim:.2f}")
                feedback_parts.append(f"    Suggestion: Provide more detail on this concept")
        
        # Missing points
        if missing_points:
            feedback_parts.append("")
            feedback_parts.append("✗ Missing Concepts:")
            for desc, awarded, max_m, sim in missing_points:
                feedback_parts.append(f"  • {desc[:80]}")
                feedback_parts.append(f"    Marks: {awarded}/{max_m} | Similarity: {sim:.2f}")
        
        # Improvement suggestions
        if missing_points or partially_matched_points:
            feedback_parts.append("")
            feedback_parts.append("Suggestions for Improvement:")
            
            if missing_points:
                feedback_parts.append("  • Include the missing concepts in your answer")
            
            if partially_matched_points:
                feedback_parts.append("  • Elaborate more on partially matched concepts")
            
            if percentage < 50:
                feedback_parts.append("  • Review the question requirements carefully")
                feedback_parts.append("  • Provide more comprehensive explanations")
        
        return "\n".join(feedback_parts)
    
    def generate_overall_summary(self, question_feedbacks: List[Dict],
                                total_score: int, max_score: int) -> str:
        """
        Generate overall evaluation summary across all questions
        
        Args:
            question_feedbacks: List of question feedback dictionaries
            total_score: Total score across all questions
            max_score: Maximum possible score
            
        Returns:
            Formatted overall summary text
        """
        summary_parts = []
        
        # Header
        summary_parts.append("=" * 60)
        summary_parts.append("OVERALL EVALUATION SUMMARY")
        summary_parts.append("=" * 60)
        summary_parts.append("")
        
        # Total score
        percentage = (total_score / max_score * 100) if max_score > 0 else 0
        summary_parts.append(f"Total Score: {total_score}/{max_score} ({percentage:.1f}%)")
        summary_parts.append("")
        
        # Overall performance
        if percentage >= 80:
            grade = "A"
            performance = "Excellent work! You have demonstrated strong understanding."
        elif percentage >= 70:
            grade = "B"
            performance = "Good work! You have shown solid understanding with room for improvement."
        elif percentage >= 60:
            grade = "C"
            performance = "Satisfactory. You have basic understanding but need more depth."
        elif percentage >= 50:
            grade = "D"
            performance = "Below expectations. Significant improvement needed."
        else:
            grade = "F"
            performance = "Needs substantial improvement. Review the material thoroughly."
        
        summary_parts.append(f"Grade: {grade}")
        summary_parts.append(f"Performance: {performance}")
        summary_parts.append("")
        
        # Question-by-question summary
        if question_feedbacks:
            summary_parts.append("Question-by-Question Performance:")
            for qf in question_feedbacks:
                q_num = qf.get('question_number', 0)
                q_marks = qf.get('marks', 0)
                q_max = qf.get('max_marks', 0)
                q_pct = (q_marks / q_max * 100) if q_max > 0 else 0
                
                status = "✓" if q_pct >= 80 else "~" if q_pct >= 60 else "✗"
                summary_parts.append(f"  {status} Question {q_num}: {q_marks}/{q_max} ({q_pct:.1f}%)")
        
        summary_parts.append("")
        
        # Key insights
        summary_parts.append("Key Insights:")
        
        # Calculate statistics
        if question_feedbacks:
            high_performing = sum(1 for qf in question_feedbacks 
                                 if (qf.get('marks', 0) / qf.get('max_marks', 1) * 100) >= 80)
            low_performing = sum(1 for qf in question_feedbacks 
                                if (qf.get('marks', 0) / qf.get('max_marks', 1) * 100) < 50)
            
            if high_performing > 0:
                summary_parts.append(f"  • Strong performance on {high_performing} question(s)")
            
            if low_performing > 0:
                summary_parts.append(f"  • Need improvement on {low_performing} question(s)")
            
            if percentage >= 70:
                summary_parts.append("  • Overall understanding is good")
            elif percentage >= 50:
                summary_parts.append("  • Basic concepts understood, but need more depth")
            else:
                summary_parts.append("  • Fundamental concepts need more attention")
        
        summary_parts.append("")
        
        # General recommendations
        summary_parts.append("General Recommendations:")
        if percentage >= 80:
            summary_parts.append("  • Continue your excellent work")
            summary_parts.append("  • Focus on maintaining consistency")
        elif percentage >= 60:
            summary_parts.append("  • Review concepts where you scored lower")
            summary_parts.append("  • Practice providing more detailed explanations")
        else:
            summary_parts.append("  • Review all course material thoroughly")
            summary_parts.append("  • Seek additional help or tutoring")
            summary_parts.append("  • Practice answering similar questions")
        
        return "\n".join(summary_parts)
    
    def format_complete_feedback(self, answer_sheet_evaluation: Dict) -> str:
        """
        Format complete feedback for an entire answer sheet
        
        Args:
            answer_sheet_evaluation: Dictionary containing complete evaluation data
            
        Returns:
            Formatted complete feedback document
        """
        feedback_parts = []
        
        # Extract data
        total_marks = answer_sheet_evaluation.get('total_marks', 0)
        max_marks = answer_sheet_evaluation.get('max_marks', 0)
        question_results = answer_sheet_evaluation.get('question_results', [])
        
        # Generate per-question feedback
        question_feedbacks = []
        for q_result in question_results:
            q_num = q_result.get('question_number', 0)
            q_marks = q_result.get('total_marks', 0)
            q_max = q_result.get('max_marks', 0)
            kp_scores = q_result.get('key_point_scores', [])
            
            # Generate feedback for this question
            q_feedback = self.generate_per_question_feedback(
                q_num, "", kp_scores, q_marks, q_max
            )
            feedback_parts.append(q_feedback)
            feedback_parts.append("")
            feedback_parts.append("")
            
            # Store for summary
            question_feedbacks.append({
                'question_number': q_num,
                'marks': q_marks,
                'max_marks': q_max
            })
        
        # Generate overall summary
        overall_summary = self.generate_overall_summary(
            question_feedbacks, total_marks, max_marks
        )
        feedback_parts.append(overall_summary)
        
        return "\n".join(feedback_parts)
    
    def highlight_matched_text(self, student_answer: str, key_point_description: str,
                              similarity_score: float) -> str:
        """
        Identify and highlight portions of student answer that match the key point
        
        Args:
            student_answer: The student's answer text
            key_point_description: The key point description
            similarity_score: The similarity score between answer and key point
            
        Returns:
            Matched text portion or empty string if no significant match
        """
        if not student_answer or not student_answer.strip():
            return ""
        
        if similarity_score < 0.6:
            # No significant match
            return ""
        
        # Extract key terms from key point description
        key_terms = self._extract_key_terms(key_point_description)
        
        if not key_terms:
            # If no key terms, return a portion of the answer
            return student_answer[:100] + "..." if len(student_answer) > 100 else student_answer
        
        # Find sentences in student answer that contain key terms
        sentences = self._split_into_sentences(student_answer)
        matched_sentences = []
        
        for sentence in sentences:
            sentence_lower = sentence.lower()
            # Check if sentence contains any key terms
            if any(term.lower() in sentence_lower for term in key_terms):
                matched_sentences.append(sentence.strip())
        
        if matched_sentences:
            matched_text = " ".join(matched_sentences)
            # Truncate if too long
            if len(matched_text) > 200:
                matched_text = matched_text[:200] + "..."
            return matched_text
        
        # Fallback: return beginning of answer
        return student_answer[:100] + "..." if len(student_answer) > 100 else student_answer
    
    def _extract_key_terms(self, text: str) -> List[str]:
        """
        Extract key terms from text (words longer than 3 characters, excluding common words)
        
        Args:
            text: Input text
            
        Returns:
            List of key terms
        """
        # Common stop words to exclude
        stop_words = {
            'the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can', 'her',
            'was', 'one', 'our', 'out', 'day', 'get', 'has', 'him', 'his', 'how',
            'man', 'new', 'now', 'old', 'see', 'two', 'way', 'who', 'boy', 'did',
            'its', 'let', 'put', 'say', 'she', 'too', 'use', 'with', 'this', 'that',
            'from', 'they', 'have', 'been', 'what', 'when', 'where', 'which', 'will',
            'about', 'after', 'before', 'other', 'should', 'would', 'could', 'their'
        }
        
        # Extract words
        words = re.findall(r'\b\w+\b', text.lower())
        
        # Filter: length > 3 and not in stop words
        key_terms = [word for word in words if len(word) > 3 and word not in stop_words]
        
        # Remove duplicates while preserving order
        seen = set()
        unique_terms = []
        for term in key_terms:
            if term not in seen:
                seen.add(term)
                unique_terms.append(term)
        
        return unique_terms[:10]  # Limit to top 10 terms
    
    def _split_into_sentences(self, text: str) -> List[str]:
        """
        Split text into sentences
        
        Args:
            text: Input text
            
        Returns:
            List of sentences
        """
        # Simple sentence splitting on common punctuation
        sentences = re.split(r'[.!?]+', text)
        return [s.strip() for s in sentences if s.strip()]
    
    def generate_explanation(self, student_answer: str, key_point_scores: List[Dict],
                           total_marks: int, max_marks: int) -> str:
        """
        Generate detailed explanation for evaluation results
        
        Args:
            student_answer: The student's answer text
            key_point_scores: List of key point score dictionaries
            total_marks: Total marks awarded
            max_marks: Maximum possible marks
            
        Returns:
            Formatted explanation text
        """
        explanation_parts = []
        
        # Overall score
        explanation_parts.append(f"Score: {total_marks}/{max_marks} marks")
        explanation_parts.append("")
        
        # Key point breakdown
        explanation_parts.append("Marks Breakdown:")
        
        for kp_score in key_point_scores:
            description = kp_score.get('description', '')
            marks_awarded = kp_score.get('marks_awarded', 0)
            max_kp_marks = kp_score.get('max_marks', 0)
            similarity = kp_score.get('similarity_score', 0.0)
            matched_text = kp_score.get('matched_text', '')
            
            # Format key point explanation
            if marks_awarded == max_kp_marks:
                status = "✓ Fully matched"
            elif marks_awarded > 0:
                status = "~ Partially matched"
            else:
                status = "✗ Not matched"
            
            explanation_parts.append(f"  {status} - {description[:60]}...")
            explanation_parts.append(f"    Marks: {marks_awarded}/{max_kp_marks}")
            explanation_parts.append(f"    Similarity: {similarity:.2f}")
            
            if matched_text:
                explanation_parts.append(f"    Matched text: \"{matched_text}\"")
            
            explanation_parts.append("")
        
        # Missing points
        missing_points = [kp for kp in key_point_scores if kp.get('marks_awarded', 0) == 0]
        if missing_points:
            explanation_parts.append("Missing Key Points:")
            for kp in missing_points:
                description = kp.get('description', '')
                explanation_parts.append(f"  - {description}")
            explanation_parts.append("")
        
        return "\n".join(explanation_parts)
    
    def create_feedback(self, missing_points: List[Dict]) -> str:
        """
        Create improvement feedback based on missing key points
        
        Args:
            missing_points: List of missing key point dictionaries
            
        Returns:
            Feedback text with improvement suggestions
        """
        if not missing_points:
            return "Excellent work! All key points were addressed."
        
        feedback_parts = []
        feedback_parts.append("Areas for Improvement:")
        
        for kp in missing_points:
            description = kp.get('description', '')
            feedback_parts.append(f"  - Consider including: {description}")
        
        return "\n".join(feedback_parts)
    
    def generate_comprehensive_explanation(self, student_answer: str,
                                          key_point_scores: List[Dict],
                                          total_marks: int, max_marks: int) -> Explanation:
        """
        Generate comprehensive explanation object with all details
        
        Args:
            student_answer: The student's answer text
            key_point_scores: List of key point score dictionaries
            total_marks: Total marks awarded
            max_marks: Maximum possible marks
            
        Returns:
            Explanation object with complete details
        """
        # Build marks breakdown
        marks_breakdown = {}
        matched_concepts = []
        missing_concepts = []
        similarity_scores = {}
        
        for idx, kp_score in enumerate(key_point_scores):
            description = kp_score.get('description', '')
            marks_awarded = kp_score.get('marks_awarded', 0)
            max_kp_marks = kp_score.get('max_marks', 0)
            similarity = kp_score.get('similarity_score', 0.0)
            
            # Create unique key by appending index to handle duplicate descriptions
            truncated_desc = description[:50] + "..." if len(description) > 50 else description
            key = f"{truncated_desc}_{idx}" if truncated_desc in marks_breakdown else truncated_desc
            
            marks_breakdown[key] = marks_awarded
            similarity_scores[key] = similarity
            
            if marks_awarded > 0:
                matched_concepts.append(description)
            else:
                missing_concepts.append(description)
        
        # Generate improvement suggestions
        improvement_suggestions = []
        if missing_concepts:
            improvement_suggestions.append("Include the following concepts in your answer:")
            for concept in missing_concepts[:3]:  # Limit to top 3
                improvement_suggestions.append(f"  - {concept}")
        
        if total_marks < max_marks * 0.5:
            improvement_suggestions.append("Review the question requirements carefully")
            improvement_suggestions.append("Provide more detailed explanations")
        
        return Explanation(
            marks_breakdown=marks_breakdown,
            matched_concepts=matched_concepts,
            missing_concepts=missing_concepts,
            improvement_suggestions=improvement_suggestions,
            similarity_scores=similarity_scores
        )
    
    def enrich_key_point_scores(self, student_answer: str,
                               key_point_scores: List[Dict]) -> List[Dict]:
        """
        Enrich key point scores with matched text highlighting
        
        Args:
            student_answer: The student's answer text
            key_point_scores: List of key point score dictionaries
            
        Returns:
            Enriched list of key point scores with matched_text populated
        """
        enriched_scores = []
        
        for kp_score in key_point_scores:
            # Create a copy to avoid modifying original
            enriched_kp = kp_score.copy()
            
            description = kp_score.get('description', '')
            similarity = kp_score.get('similarity_score', 0.0)
            
            # Highlight matched text
            matched_text = self.highlight_matched_text(student_answer, description, similarity)
            enriched_kp['matched_text'] = matched_text
            
            enriched_scores.append(enriched_kp)
        
        return enriched_scores


# Global instance for reuse
_explanation_generator = None


def get_explanation_generator() -> ExplanationGenerator:
    """Get or create the global explanation generator instance"""
    global _explanation_generator
    if _explanation_generator is None:
        _explanation_generator = ExplanationGenerator()
    return _explanation_generator
