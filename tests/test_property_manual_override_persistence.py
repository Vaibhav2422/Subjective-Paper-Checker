"""
Property-based test for manual override persistence

Feature: ai-answer-evaluation, Property 20: Manual Override Persistence
Validates: Requirements 6.4, 6.5

Property: For any manual mark override, the system should store both the original 
AI-calculated marks and the teacher-adjusted marks, maintaining both values permanently.
"""
import pytest
from hypothesis import given, strategies as st, settings, assume, HealthCheck
from sqlalchemy.orm import Session

from app.models.rubric import Rubric, Question, KeyPoint
from app.models.answer_sheet import AnswerSheet, ProcessingStatus
from app.models.evaluation import Evaluation, QuestionEvaluation
from app.services.results_service import get_results_service


# Strategy for generating valid marks (0-10 to match test question max_marks)
marks_strategy = st.integers(min_value=0, max_value=10)

# Strategy for generating question numbers
question_number_strategy = st.integers(min_value=1, max_value=20)


@pytest.fixture(scope="session")
def base_test_data(temp_db):
    """Setup base test data that persists across all tests in the session"""
    engine, SessionLocal, _ = temp_db
    db = SessionLocal()
    
    try:
        # Create a rubric with a question
        rubric = Rubric(name="Test Rubric")
        db.add(rubric)
        db.flush()
        
        question = Question(
            rubric_id=rubric.id,
            question_number=1,
            question_text="Test question",
            max_marks=10,
            model_answer="Test answer"
        )
        db.add(question)
        db.flush()
        
        # Create an answer sheet
        answer_sheet = AnswerSheet(
            student_id="TEST001",
            file_path="/tmp/test.pdf",
            original_filename="test.pdf",
            file_size=1024,
            mime_type="application/pdf",
            status=ProcessingStatus.COMPLETED
        )
        db.add(answer_sheet)
        db.commit()
        
        # Store IDs for later use
        data = {
            "rubric_id": rubric.id,
            "question_id": question.id,
            "answer_sheet_id": answer_sheet.id
        }
        
        return data
    finally:
        db.close()


@pytest.fixture
def setup_test_data(db_session: Session, base_test_data):
    """Setup test data for each test, creating fresh evaluation data"""
    # Get base data IDs
    rubric_id = base_test_data["rubric_id"]
    question_id = base_test_data["question_id"]
    answer_sheet_id = base_test_data["answer_sheet_id"]
    
    # Clean up any existing evaluations for this answer sheet to ensure fresh state
    db_session.query(QuestionEvaluation).filter(
        QuestionEvaluation.evaluation_id.in_(
            db_session.query(Evaluation.id).filter(
                Evaluation.answer_sheet_id == answer_sheet_id
            )
        )
    ).delete(synchronize_session=False)
    
    db_session.query(Evaluation).filter(
        Evaluation.answer_sheet_id == answer_sheet_id
    ).delete(synchronize_session=False)
    
    db_session.commit()
    
    # Create a fresh evaluation for this test
    evaluation = Evaluation(
        answer_sheet_id=answer_sheet_id,
        rubric_id=rubric_id,
        total_marks=5,  # Set initial total to match question eval
        max_marks=10
    )
    db_session.add(evaluation)
    db_session.flush()
    
    # Get the question to retrieve its question_number
    question = db_session.query(Question).filter(Question.id == question_id).first()
    
    # Create a fresh question evaluation
    question_eval = QuestionEvaluation(
        evaluation_id=evaluation.id,
        question_id=question_id,
        question_number=question.question_number,
        student_answer="Student answer",
        marks_awarded=5,
        ai_marks=5,
        manual_override=False,
        explanation="AI evaluation",
        key_point_scores=[]
    )
    db_session.add(question_eval)
    db_session.commit()
    
    # Return IDs instead of objects to avoid stale references
    return {
        "rubric_id": rubric_id,
        "question_id": question_id,
        "answer_sheet_id": answer_sheet_id,
        "evaluation_id": evaluation.id,
        "question_eval_id": question_eval.id
    }


@settings(
    max_examples=100, 
    deadline=None, 
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.filter_too_much]
)
@given(
    new_marks=marks_strategy,
    explanation=st.text(min_size=0, max_size=200)
)
def test_manual_override_stores_both_ai_and_manual_marks(
    db_session: Session,
    setup_test_data,
    new_marks: int,
    explanation: str
):
    """
    Property: For any manual mark override, the system should store both the original 
    AI-calculated marks and the teacher-adjusted marks.
    
    **Validates: Requirements 6.4, 6.5**
    """
    # Get fresh data using IDs
    question_eval = db_session.query(QuestionEvaluation).filter(
        QuestionEvaluation.id == setup_test_data["question_eval_id"]
    ).first()
    question = db_session.query(Question).filter(
        Question.id == setup_test_data["question_id"]
    ).first()
    
    # Store original AI marks before any override
    if not question_eval.manual_override:
        original_ai_marks = question_eval.marks_awarded
    else:
        original_ai_marks = question_eval.ai_marks
    
    # Apply manual override
    results_service = get_results_service(db_session)
    
    try:
        success = results_service.apply_manual_override(
            question_evaluation_id=question_eval.id,
            new_marks=new_marks,
            explanation=explanation if explanation else None
        )
        
        assert success, "Manual override should succeed"
        
        # Query fresh data after override (service commits internally)
        question_eval = db_session.query(QuestionEvaluation).filter(
            QuestionEvaluation.id == setup_test_data["question_eval_id"]
        ).first()
        
        # Verify both AI marks and manual marks are stored
        assert question_eval.ai_marks == original_ai_marks, \
            "Original AI marks should be preserved"
        
        assert question_eval.marks_awarded == new_marks, \
            "Marks awarded should be updated to new marks"
        
        assert question_eval.manual_override is True, \
            "Manual override flag should be set"
        
        # Query again to verify persistence
        persisted_eval = db_session.query(QuestionEvaluation).filter(
            QuestionEvaluation.id == question_eval.id
        ).first()
        
        assert persisted_eval is not None, "Question evaluation should persist"
        assert persisted_eval.ai_marks == original_ai_marks, \
            "AI marks should persist after commit"
        assert persisted_eval.marks_awarded == new_marks, \
            "Manual marks should persist after commit"
        assert persisted_eval.manual_override is True, \
            "Manual override flag should persist"
        
    except ValueError as e:
        # Expected for invalid inputs
        if new_marks > question.max_marks:
            assert "exceed maximum" in str(e).lower()
        elif new_marks < 0:
            assert "negative" in str(e).lower()
        else:
            raise


@settings(
    max_examples=100, 
    deadline=None, 
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.filter_too_much]
)
@given(
    first_override=marks_strategy,
    second_override=marks_strategy
)
def test_multiple_overrides_preserve_original_ai_marks(
    db_session: Session,
    setup_test_data,
    first_override: int,
    second_override: int
):
    """
    Property: Multiple manual overrides should always preserve the original AI marks,
    not the previous manual override.
    
    **Validates: Requirements 6.4, 6.5**
    """
    # Get fresh data using IDs
    question_eval = db_session.query(QuestionEvaluation).filter(
        QuestionEvaluation.id == setup_test_data["question_eval_id"]
    ).first()
    question = db_session.query(Question).filter(
        Question.id == setup_test_data["question_id"]
    ).first()
    
    # Store original AI marks before any override
    if not question_eval.manual_override:
        original_ai_marks = question_eval.marks_awarded
    else:
        original_ai_marks = question_eval.ai_marks
    
    # Apply first manual override
    results_service = get_results_service(db_session)
    
    try:
        # First override
        results_service.apply_manual_override(
            question_evaluation_id=question_eval.id,
            new_marks=first_override,
            explanation="First override"
        )
        
        # Query fresh data after first override
        question_eval = db_session.query(QuestionEvaluation).filter(
            QuestionEvaluation.id == setup_test_data["question_eval_id"]
        ).first()
        
        # Verify AI marks preserved after first override
        assert question_eval.ai_marks == original_ai_marks, \
            "Original AI marks should be preserved after first override"
        assert question_eval.marks_awarded == first_override
        
        # Second override
        results_service.apply_manual_override(
            question_evaluation_id=question_eval.id,
            new_marks=second_override,
            explanation="Second override"
        )
        
        # Query fresh data after second override
        question_eval = db_session.query(QuestionEvaluation).filter(
            QuestionEvaluation.id == setup_test_data["question_eval_id"]
        ).first()
        
        # Verify AI marks still preserved after second override
        assert question_eval.ai_marks == original_ai_marks, \
            "Original AI marks should still be preserved after second override"
        assert question_eval.marks_awarded == second_override
        assert question_eval.manual_override is True
        
        # Verify persistence
        persisted_eval = db_session.query(QuestionEvaluation).filter(
            QuestionEvaluation.id == setup_test_data["question_eval_id"]
        ).first()
        
        assert persisted_eval.ai_marks == original_ai_marks, \
            "Original AI marks should persist through multiple overrides"
        assert persisted_eval.marks_awarded == second_override
        
    except ValueError:
        # Expected for invalid inputs
        pass


@settings(
    max_examples=50, 
    deadline=None, 
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.filter_too_much]
)
@given(
    override_marks=marks_strategy
)
def test_evaluation_total_updates_with_override(
    db_session: Session,
    setup_test_data,
    override_marks: int
):
    """
    Property: When a manual override is applied, the evaluation total marks
    should be recalculated to reflect the change.
    
    **Validates: Requirements 6.4**
    """
    # Get fresh data using IDs
    question_eval = db_session.query(QuestionEvaluation).filter(
        QuestionEvaluation.id == setup_test_data["question_eval_id"]
    ).first()
    question = db_session.query(Question).filter(
        Question.id == setup_test_data["question_id"]
    ).first()
    evaluation = db_session.query(Evaluation).filter(
        Evaluation.id == setup_test_data["evaluation_id"]
    ).first()
    
    # Store original values
    original_question_marks = question_eval.marks_awarded
    
    # Calculate what the evaluation total should be before override
    # (sum of all question evaluations for this evaluation)
    current_total = db_session.query(QuestionEvaluation).filter(
        QuestionEvaluation.evaluation_id == evaluation.id
    ).with_entities(QuestionEvaluation.marks_awarded).all()
    original_total = sum(marks[0] for marks in current_total)
    
    # Apply manual override
    results_service = get_results_service(db_session)
    
    try:
        results_service.apply_manual_override(
            question_evaluation_id=question_eval.id,
            new_marks=override_marks,
            explanation="Test override"
        )
        
        # Expire all cached objects to force fresh queries
        db_session.expire_all()
        
        # Query fresh data after override (service commits internally)
        evaluation = db_session.query(Evaluation).filter(
            Evaluation.id == setup_test_data["evaluation_id"]
        ).first()
        question_eval = db_session.query(QuestionEvaluation).filter(
            QuestionEvaluation.id == setup_test_data["question_eval_id"]
        ).first()
        
        # Calculate expected total
        marks_difference = override_marks - original_question_marks
        expected_total = original_total + marks_difference
        
        # Verify evaluation total updated
        assert evaluation.total_marks == expected_total, \
            f"Evaluation total should be updated from {original_total} to {expected_total}, got {evaluation.total_marks}"
        
        # Verify persistence
        persisted_eval = db_session.query(Evaluation).filter(
            Evaluation.id == evaluation.id
        ).first()
        
        assert persisted_eval.total_marks == expected_total, \
            "Updated evaluation total should persist"
        
    except ValueError:
        # Expected for invalid inputs
        pass
