"""
Property-based tests for results calculation accuracy

Feature: ai-answer-evaluation
Property 18: Results Calculation Accuracy
Validates: Requirements 6.1, 6.2
"""
import pytest
from hypothesis import given, strategies as st, settings
from app.services.evaluation_service import EvaluationService
import uuid


# Initialize evaluation service for tests
@pytest.fixture(scope="module")
def evaluation_service():
    """Fixture to provide evaluation service instance"""
    return EvaluationService()


# Strategy for generating key points
def key_point_strategy():
    """Generate a valid key point dictionary"""
    return st.fixed_dictionaries({
        'id': st.uuids().map(str),
        'description': st.text(
            alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'), min_codepoint=32, max_codepoint=126),
            min_size=5,
            max_size=100
        ).filter(lambda x: x.strip()),
        'marks': st.integers(min_value=1, max_value=10)
    })


# Strategy for generating questions
def question_strategy():
    """Generate a valid question dictionary"""
    key_points = st.lists(key_point_strategy(), min_size=1, max_size=5)
    
    @st.composite
    def _question(draw):
        kps = draw(key_points)
        max_marks = sum(kp['marks'] for kp in kps)
        return {
            'id': str(uuid.uuid4()),
            'question_number': draw(st.integers(min_value=1, max_value=20)),
            'max_marks': max_marks,
            'key_points': kps
        }
    
    return _question()


# Strategy for generating student answers
answer_strategy = st.text(
    alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'), min_codepoint=32, max_codepoint=126),
    min_size=5,
    max_size=200
).filter(lambda x: x.strip())


@settings(max_examples=100, deadline=None)
@given(
    student_answer=answer_strategy,
    question=question_strategy()
)
def test_question_marks_equal_sum_of_key_point_marks(evaluation_service, student_answer, question):
    """
    Property 18: Results Calculation Accuracy (Part 1)
    
    For any completed evaluation, per-question marks should equal the sum of 
    all key point marks for that question.
    
    Validates: Requirements 6.1, 6.2
    """
    # Evaluate the question
    result = evaluation_service.evaluate_question(
        question_id=question['id'],
        question_number=question['question_number'],
        student_answer=student_answer,
        key_points=question['key_points'],
        max_marks=question['max_marks']
    )
    
    # Calculate sum of key point marks
    sum_of_key_point_marks = sum(kp.marks_awarded for kp in result.key_point_scores)
    
    # Assert that total marks equals sum of key point marks (or max_marks if sum exceeds it)
    expected_total = min(sum_of_key_point_marks, result.max_marks)
    assert result.total_marks == expected_total, \
        f"Total marks {result.total_marks} does not equal sum of key point marks {sum_of_key_point_marks} (capped at {result.max_marks})"


@settings(max_examples=100, deadline=None)
@given(
    questions=st.lists(question_strategy(), min_size=1, max_size=5)
)
def test_total_score_equals_sum_of_question_marks(evaluation_service, questions):
    """
    Property 18: Results Calculation Accuracy (Part 2)
    
    For any completed evaluation, the total score should equal the sum of 
    all individual question marks.
    
    Validates: Requirements 6.1, 6.2
    """
    # Create segmented answers (one for each question)
    segmented_answers = {}
    for q in questions:
        segmented_answers[q['question_number']] = "This is a student answer for the question"
    
    # Evaluate the answer sheet
    answer_sheet_id = str(uuid.uuid4())
    rubric_id = str(uuid.uuid4())
    
    evaluation = evaluation_service.evaluate_answer_sheet(
        answer_sheet_id=answer_sheet_id,
        rubric_id=rubric_id,
        segmented_answers=segmented_answers,
        questions=questions
    )
    
    # Calculate sum of question marks
    sum_of_question_marks = sum(qr.total_marks for qr in evaluation.question_results)
    
    # Assert that total score equals sum of question marks
    assert evaluation.total_marks == sum_of_question_marks, \
        f"Total score {evaluation.total_marks} does not equal sum of question marks {sum_of_question_marks}"
    
    # Assert that max marks equals sum of question max marks
    sum_of_max_marks = sum(qr.max_marks for qr in evaluation.question_results)
    assert evaluation.max_marks == sum_of_max_marks, \
        f"Max marks {evaluation.max_marks} does not equal sum of question max marks {sum_of_max_marks}"


@settings(max_examples=100, deadline=None)
@given(
    student_answer=answer_strategy,
    question=question_strategy()
)
def test_question_marks_never_exceed_max_marks(evaluation_service, student_answer, question):
    """
    Property: Question marks should never exceed max marks
    """
    result = evaluation_service.evaluate_question(
        question_id=question['id'],
        question_number=question['question_number'],
        student_answer=student_answer,
        key_points=question['key_points'],
        max_marks=question['max_marks']
    )
    
    assert result.total_marks <= result.max_marks, \
        f"Total marks {result.total_marks} exceeds max marks {result.max_marks}"


@settings(max_examples=100, deadline=None)
@given(
    questions=st.lists(question_strategy(), min_size=1, max_size=5)
)
def test_answer_sheet_marks_never_exceed_max_marks(evaluation_service, questions):
    """
    Property: Answer sheet total marks should never exceed max marks
    """
    segmented_answers = {}
    for q in questions:
        segmented_answers[q['question_number']] = "Student answer"
    
    evaluation = evaluation_service.evaluate_answer_sheet(
        answer_sheet_id=str(uuid.uuid4()),
        rubric_id=str(uuid.uuid4()),
        segmented_answers=segmented_answers,
        questions=questions
    )
    
    assert evaluation.total_marks <= evaluation.max_marks, \
        f"Total marks {evaluation.total_marks} exceeds max marks {evaluation.max_marks}"


def test_empty_answer_sheet_evaluation(evaluation_service):
    """
    Test that evaluating with no questions results in zero marks
    """
    evaluation = evaluation_service.evaluate_answer_sheet(
        answer_sheet_id=str(uuid.uuid4()),
        rubric_id=str(uuid.uuid4()),
        segmented_answers={},
        questions=[]
    )
    
    assert evaluation.total_marks == 0
    assert evaluation.max_marks == 0
    assert len(evaluation.question_results) == 0


def test_missing_answer_for_question(evaluation_service):
    """
    Test that missing answers result in zero marks for that question
    """
    question = {
        'id': str(uuid.uuid4()),
        'question_number': 1,
        'max_marks': 10,
        'key_points': [{
            'id': str(uuid.uuid4()),
            'description': 'Key point description',
            'marks': 5
        }]
    }
    
    # No answer provided for question 1
    segmented_answers = {}
    
    evaluation = evaluation_service.evaluate_answer_sheet(
        answer_sheet_id=str(uuid.uuid4()),
        rubric_id=str(uuid.uuid4()),
        segmented_answers=segmented_answers,
        questions=[question]
    )
    
    assert evaluation.total_marks == 0
    assert len(evaluation.question_results) == 1
    assert evaluation.question_results[0].total_marks == 0
