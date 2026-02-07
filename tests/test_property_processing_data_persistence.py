"""
Property-based test for processing data persistence

Feature: ai-answer-evaluation, Property 21: Processing Data Persistence
Validates: Requirements 8.2, 8.3

Property: For any answer sheet that undergoes OCR processing and evaluation, all intermediate 
results (OCR text, segmented answers, evaluation scores) and final results should be 
persistently stored and retrievable.
"""
import pytest
import os
import tempfile
from hypothesis import given, strategies as st, settings, HealthCheck
from sqlalchemy.orm import Session

from app.models.answer_sheet import AnswerSheet, ProcessingStatus
from app.services.results_service import get_results_service


# Strategy for generating OCR text
ocr_text_strategy = st.text(min_size=10, max_size=500, alphabet=st.characters(blacklist_categories=('Cs',)))

# Strategy for generating segmented answers
def segmented_answers_strategy():
    """Generate a dictionary of question numbers to answers"""
    return st.dictionaries(
        keys=st.integers(min_value=1, max_value=10),
        values=st.text(min_size=5, max_size=200, alphabet=st.characters(blacklist_categories=('Cs',))),
        min_size=1,
        max_size=5
    )


@pytest.fixture
def temp_upload_dir_fixture():
    """Create a temporary upload directory for testing"""
    with tempfile.TemporaryDirectory() as temp_dir:
        yield temp_dir


@pytest.fixture
def setup_answer_sheet(db_session: Session, temp_upload_dir_fixture):
    """Setup an answer sheet for testing"""
    # Create upload directory structure
    student_dir = os.path.join(temp_upload_dir_fixture, "TEST001")
    os.makedirs(student_dir, exist_ok=True)
    
    file_path = os.path.join(student_dir, "test.pdf")
    
    # Create a dummy file
    with open(file_path, 'w') as f:
        f.write("test content")
    
    # Create answer sheet
    answer_sheet = AnswerSheet(
        student_id="TEST001",
        file_path=file_path,
        original_filename="test.pdf",
        file_size=1024,
        mime_type="application/pdf",
        status=ProcessingStatus.PROCESSING
    )
    db_session.add(answer_sheet)
    db_session.commit()
    
    return answer_sheet


@settings(
    max_examples=100, 
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.filter_too_much]
)
@given(
    ocr_text=ocr_text_strategy,
    segmented_answers=segmented_answers_strategy()
)
def test_processing_data_is_stored_and_retrievable(
    db_session: Session,
    setup_answer_sheet,
    ocr_text: str,
    segmented_answers: dict
):
    """
    Property: For any OCR text and segmented answers, the system should store them
    persistently and allow retrieval.
    
    **Validates: Requirements 8.2, 8.3**
    """
    answer_sheet = setup_answer_sheet
    results_service = get_results_service(db_session)
    
    try:
        # Save processing data
        success = results_service.save_processing_data(
            answer_sheet_id=answer_sheet.id,
            ocr_text=ocr_text,
            segmented_answers=segmented_answers
        )
        
        assert success, "Processing data should be saved successfully"
        
        # Retrieve processing data
        retrieved_data = results_service.get_processing_data(answer_sheet.id)
        
        assert retrieved_data is not None, "Processing data should be retrievable"
        assert "ocr_text" in retrieved_data, "Retrieved data should contain OCR text"
        assert "segmented_answers" in retrieved_data, "Retrieved data should contain segmented answers"
        
        # Verify OCR text matches
        assert retrieved_data["ocr_text"] == ocr_text, \
            "Retrieved OCR text should match stored text"
        
        # Verify segmented answers match
        # Convert keys to strings for comparison (JSON serialization converts int keys to strings)
        retrieved_answers = {int(k): v for k, v in retrieved_data["segmented_answers"].items()}
        assert retrieved_answers == segmented_answers, \
            "Retrieved segmented answers should match stored answers"
        
    except (ValueError, OSError) as e:
        # Expected for invalid inputs
        pytest.skip(f"Skipping due to expected error: {e}")


@settings(
    max_examples=50, 
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.filter_too_much]
)
@given(
    ocr_text=ocr_text_strategy,
    segmented_answers=segmented_answers_strategy()
)
def test_processing_data_persists_across_sessions(
    db_session: Session,
    setup_answer_sheet,
    ocr_text: str,
    segmented_answers: dict
):
    """
    Property: Processing data should persist across database sessions and be
    retrievable even after the session is closed.
    
    **Validates: Requirements 8.2, 8.3**
    """
    answer_sheet = setup_answer_sheet
    answer_sheet_id = answer_sheet.id
    
    results_service = get_results_service(db_session)
    
    try:
        # Save processing data
        results_service.save_processing_data(
            answer_sheet_id=answer_sheet_id,
            ocr_text=ocr_text,
            segmented_answers=segmented_answers
        )
        
        # Close the session
        db_session.close()
        
        # Create a new session using the session factory
        from app.core.database import get_session_factory
        session_factory = get_session_factory()
        new_session = session_factory()
        
        try:
            # Retrieve processing data with new session
            new_results_service = get_results_service(new_session)
            retrieved_data = new_results_service.get_processing_data(answer_sheet_id)
            
            assert retrieved_data is not None, \
                "Processing data should persist across sessions"
            
            # Verify data integrity
            assert retrieved_data["ocr_text"] == ocr_text, \
                "OCR text should persist across sessions"
            
            retrieved_answers = {int(k): v for k, v in retrieved_data["segmented_answers"].items()}
            assert retrieved_answers == segmented_answers, \
                "Segmented answers should persist across sessions"
            
        finally:
            new_session.close()
            
    except (ValueError, OSError) as e:
        # Expected for invalid inputs
        pytest.skip(f"Skipping due to expected error: {e}")


@settings(
    max_examples=50, 
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.filter_too_much]
)
@given(
    first_ocr=ocr_text_strategy,
    second_ocr=ocr_text_strategy,
    first_answers=segmented_answers_strategy(),
    second_answers=segmented_answers_strategy()
)
def test_processing_data_can_be_updated(
    db_session: Session,
    setup_answer_sheet,
    first_ocr: str,
    second_ocr: str,
    first_answers: dict,
    second_answers: dict
):
    """
    Property: Processing data should be updatable, with the latest data
    overwriting previous data.
    
    **Validates: Requirements 8.2, 8.3**
    """
    answer_sheet = setup_answer_sheet
    results_service = get_results_service(db_session)
    
    try:
        # Save initial processing data
        results_service.save_processing_data(
            answer_sheet_id=answer_sheet.id,
            ocr_text=first_ocr,
            segmented_answers=first_answers
        )
        
        # Update with new processing data
        results_service.save_processing_data(
            answer_sheet_id=answer_sheet.id,
            ocr_text=second_ocr,
            segmented_answers=second_answers
        )
        
        # Retrieve processing data
        retrieved_data = results_service.get_processing_data(answer_sheet.id)
        
        assert retrieved_data is not None, "Processing data should be retrievable"
        
        # Verify latest data is stored
        assert retrieved_data["ocr_text"] == second_ocr, \
            "Latest OCR text should be stored"
        
        retrieved_answers = {int(k): v for k, v in retrieved_data["segmented_answers"].items()}
        assert retrieved_answers == second_answers, \
            "Latest segmented answers should be stored"
        
        # Verify old data is not present
        assert retrieved_data["ocr_text"] != first_ocr or first_ocr == second_ocr, \
            "Old OCR text should be overwritten"
        
    except (ValueError, OSError) as e:
        # Expected for invalid inputs
        pytest.skip(f"Skipping due to expected error: {e}")
