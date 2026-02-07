"""
Property-based tests for comprehensive feedback generation

Feature: ai-answer-evaluation
Property 19: Comprehensive Feedback Generation
Validates: Requirements 6.3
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


# Strategy for generating key point scores
def key_point_score_strategy():
    """Generate a valid key point score dictionary"""
    return st.fixed_dictionaries({
        'key_point_id': st.uuids().map(str),
        'description': st.text(
            alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'), min_codepoint=32, max_codepoint=126),
            min_size=10,
            max_size=100
        ).filter(lambda x: x.strip()),
        'max_marks': st.integers(min_value=1, max_value=10),
        'similarity_score': st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False),
        'marks_awarded': st.integers(min_value=0, max_value=10),
        'matched_text': st.text(max_size=100)
    }).filter(lambda kp: kp['marks_awarded'] <= kp['max_marks'])


# Strategy for generating question results
def question_result_strategy():
    """Generate a valid question result dictionary"""
    return st.fixed_dictionaries({
        'question_number': st.integers(min_value=1, max_value=20),
        'total_marks': st.integers(min_value=0, max_value=50),
        'max_marks': st.integers(min_value=1, max_value=50),
        'key_point_scores': st.lists(key_point_score_strategy(), min_size=1, max_size=5)
    }).filter(lambda q: q['total_marks'] <= q['max_marks'])


@settings(max_examples=100, deadline=None)
@given(
    question_number=st.integers(min_value=1, max_value=20),
    student_answer=st.text(
        alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'), min_codepoint=32, max_codepoint=126),
        min_size=10,
        max_size=200
    ).filter(lambda x: x.strip()),
    key_point_scores=st.lists(key_point_score_strategy(), min_size=1, max_size=5),
    total_marks=st.integers(min_value=0, max_value=50),
    max_marks=st.integers(min_value=1, max_value=50)
)
def test_per_question_feedback_generated(explanation_generator, question_number,
                                        student_answer, key_point_scores,
                                        total_marks, max_marks):
    """
    Property 19: Comprehensive Feedback Generation - Per Question
    
    For any evaluated answer sheet, the system should generate detailed 
    explanations for every question that was evaluated.
    
    Validates: Requirements 6.3
    """
    # Ensure total_marks doesn't exceed max_marks
    total_marks = min(total_marks, max_marks)
    
    # Generate per-question feedback
    feedback = explanation_generator.generate_per_question_feedback(
        question_number, student_answer, key_point_scores, total_marks, max_marks
    )
    
    # Assert feedback is not empty
    assert feedback, "Feedback should not be empty"
    assert isinstance(feedback, str), "Feedback should be a string"
    
    # Assert feedback includes question number
    assert f"Question {question_number}" in feedback, \
        f"Feedback should mention question number {question_number}"
    
    # Assert feedback includes score
    assert f"{total_marks}/{max_marks}" in feedback, \
        "Feedback should include the score"
    
    # Assert feedback includes performance assessment
    assert any(word in feedback for word in ['Excellent', 'Good', 'Satisfactory', 'Needs Improvement']), \
        "Feedback should include performance assessment"
    
    # Assert feedback includes detailed breakdown
    assert "Detailed Breakdown" in feedback or "Breakdown" in feedback, \
        "Feedback should include detailed breakdown"


@settings(max_examples=100, deadline=None)
@given(
    question_results=st.lists(question_result_strategy(), min_size=1, max_size=5)
)
def test_overall_summary_generated(explanation_generator, question_results):
    """
    Property 19: Comprehensive Feedback Generation - Overall Summary
    
    For any evaluated answer sheet, the system should generate an overall
    evaluation summary with insights across all questions.
    
    Validates: Requirements 6.3
    """
    # Calculate totals
    total_score = sum(q['total_marks'] for q in question_results)
    max_score = sum(q['max_marks'] for q in question_results)
    
    # Prepare question feedbacks
    question_feedbacks = [
        {
            'question_number': q['question_number'],
            'marks': q['total_marks'],
            'max_marks': q['max_marks']
        }
        for q in question_results
    ]
    
    # Generate overall summary
    summary = explanation_generator.generate_overall_summary(
        question_feedbacks, total_score, max_score
    )
    
    # Assert summary is not empty
    assert summary, "Summary should not be empty"
    assert isinstance(summary, str), "Summary should be a string"
    
    # Assert summary includes total score
    assert f"{total_score}/{max_score}" in summary, \
        "Summary should include total score"
    
    # Assert summary includes overall performance
    assert any(word in summary for word in ['Excellent', 'Good', 'Satisfactory', 'Below', 'Needs']), \
        "Summary should include overall performance assessment"
    
    # Assert summary includes grade
    assert any(grade in summary for grade in ['A', 'B', 'C', 'D', 'F']), \
        "Summary should include a grade"
    
    # Assert summary includes recommendations
    assert "Recommendations" in summary or "Recommendation" in summary, \
        "Summary should include recommendations"


@settings(max_examples=100, deadline=None)
@given(
    question_results=st.lists(question_result_strategy(), min_size=1, max_size=5)
)
def test_complete_feedback_includes_all_questions(explanation_generator, question_results):
    """
    Property: Complete feedback should include feedback for all questions
    
    For any answer sheet evaluation, the complete feedback should include
    detailed feedback for every question.
    
    Validates: Requirements 6.3
    """
    # Calculate totals
    total_marks = sum(q['total_marks'] for q in question_results)
    max_marks = sum(q['max_marks'] for q in question_results)
    
    # Create answer sheet evaluation
    answer_sheet_evaluation = {
        'total_marks': total_marks,
        'max_marks': max_marks,
        'question_results': question_results
    }
    
    # Format complete feedback
    complete_feedback = explanation_generator.format_complete_feedback(
        answer_sheet_evaluation
    )
    
    # Assert complete feedback is not empty
    assert complete_feedback, "Complete feedback should not be empty"
    
    # Assert feedback includes all question numbers
    for q_result in question_results:
        q_num = q_result['question_number']
        assert f"Question {q_num}" in complete_feedback, \
            f"Complete feedback should include Question {q_num}"
    
    # Assert feedback includes overall summary
    assert "OVERALL EVALUATION SUMMARY" in complete_feedback or "Overall" in complete_feedback, \
        "Complete feedback should include overall summary"


@settings(max_examples=100, deadline=None)
@given(
    question_number=st.integers(min_value=1, max_value=20),
    key_point_scores=st.lists(key_point_score_strategy(), min_size=1, max_size=5),
    total_marks=st.integers(min_value=0, max_value=50),
    max_marks=st.integers(min_value=1, max_value=50)
)
def test_feedback_includes_improvement_suggestions(explanation_generator, question_number,
                                                  key_point_scores, total_marks, max_marks):
    """
    Property: Feedback should include improvement suggestions when applicable
    
    For any question with missing or partially matched points, the feedback
    should include specific suggestions for improvement.
    
    Validates: Requirements 6.3
    """
    # Ensure total_marks doesn't exceed max_marks
    total_marks = min(total_marks, max_marks)
    
    # Check if there are missing or partial points
    has_missing = any(kp['marks_awarded'] == 0 for kp in key_point_scores)
    has_partial = any(0 < kp['marks_awarded'] < kp['max_marks'] for kp in key_point_scores)
    
    # Generate feedback
    feedback = explanation_generator.generate_per_question_feedback(
        question_number, "", key_point_scores, total_marks, max_marks
    )
    
    # If there are missing or partial points, feedback should include suggestions
    if has_missing or has_partial:
        assert "Suggestions" in feedback or "Improvement" in feedback, \
            "Feedback should include improvement suggestions when points are missing or partial"


def test_feedback_for_perfect_score(explanation_generator):
    """
    Test feedback generation for a perfect score
    """
    question_number = 1
    student_answer = "Photosynthesis is the process by which plants convert light energy into chemical energy"
    key_point_scores = [
        {
            'key_point_id': str(uuid.uuid4()),
            'description': 'Photosynthesis converts light to chemical energy',
            'max_marks': 5,
            'similarity_score': 0.95,
            'marks_awarded': 5,
            'matched_text': 'plants convert light energy into chemical energy'
        }
    ]
    total_marks = 5
    max_marks = 5
    
    feedback = explanation_generator.generate_per_question_feedback(
        question_number, student_answer, key_point_scores, total_marks, max_marks
    )
    
    assert "5/5" in feedback
    assert "100" in feedback  # 100%
    assert "Excellent" in feedback
    assert "Fully Addressed" in feedback or "✓" in feedback


def test_feedback_for_zero_score(explanation_generator):
    """
    Test feedback generation for a zero score
    """
    question_number = 1
    student_answer = "The sky is blue"
    key_point_scores = [
        {
            'key_point_id': str(uuid.uuid4()),
            'description': 'Photosynthesis converts light to chemical energy',
            'max_marks': 5,
            'similarity_score': 0.1,
            'marks_awarded': 0,
            'matched_text': ''
        }
    ]
    total_marks = 0
    max_marks = 5
    
    feedback = explanation_generator.generate_per_question_feedback(
        question_number, student_answer, key_point_scores, total_marks, max_marks
    )
    
    assert "0/5" in feedback
    assert "Needs Improvement" in feedback
    assert "Missing" in feedback or "✗" in feedback


def test_feedback_for_partial_score(explanation_generator):
    """
    Test feedback generation for a partial score
    """
    question_number = 1
    student_answer = "Plants use light"
    key_point_scores = [
        {
            'key_point_id': str(uuid.uuid4()),
            'description': 'Photosynthesis converts light to chemical energy',
            'max_marks': 5,
            'similarity_score': 0.65,
            'marks_awarded': 2,
            'matched_text': 'Plants use light'
        }
    ]
    total_marks = 2
    max_marks = 5
    
    feedback = explanation_generator.generate_per_question_feedback(
        question_number, student_answer, key_point_scores, total_marks, max_marks
    )
    
    assert "2/5" in feedback
    assert "Partially" in feedback or "~" in feedback
    assert "Suggestions" in feedback or "Improvement" in feedback


def test_overall_summary_with_multiple_questions(explanation_generator):
    """
    Test overall summary generation with multiple questions
    """
    question_feedbacks = [
        {'question_number': 1, 'marks': 8, 'max_marks': 10},
        {'question_number': 2, 'marks': 5, 'max_marks': 10},
        {'question_number': 3, 'marks': 9, 'max_marks': 10}
    ]
    total_score = 22
    max_score = 30
    
    summary = explanation_generator.generate_overall_summary(
        question_feedbacks, total_score, max_score
    )
    
    assert "22/30" in summary
    assert "Question 1" in summary
    assert "Question 2" in summary
    assert "Question 3" in summary
    assert "Key Insights" in summary or "Insights" in summary


def test_complete_feedback_structure(explanation_generator):
    """
    Test that complete feedback has proper structure
    """
    question_results = [
        {
            'question_number': 1,
            'total_marks': 8,
            'max_marks': 10,
            'key_point_scores': [
                {
                    'key_point_id': str(uuid.uuid4()),
                    'description': 'Key concept 1',
                    'max_marks': 5,
                    'similarity_score': 0.85,
                    'marks_awarded': 5,
                    'matched_text': 'relevant text'
                },
                {
                    'key_point_id': str(uuid.uuid4()),
                    'description': 'Key concept 2',
                    'max_marks': 5,
                    'similarity_score': 0.65,
                    'marks_awarded': 3,
                    'matched_text': 'partial text'
                }
            ]
        }
    ]
    
    answer_sheet_evaluation = {
        'total_marks': 8,
        'max_marks': 10,
        'question_results': question_results
    }
    
    complete_feedback = explanation_generator.format_complete_feedback(
        answer_sheet_evaluation
    )
    
    # Should have question feedback
    assert "Question 1 Feedback" in complete_feedback
    
    # Should have overall summary
    assert "OVERALL EVALUATION SUMMARY" in complete_feedback
    
    # Should have score information
    assert "8/10" in complete_feedback
