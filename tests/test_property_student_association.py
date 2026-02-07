"""
Property test for student association persistence
Feature: ai-answer-evaluation, Property 5: Student Association Persistence
"""
import pytest
import tempfile
import os
import io
from hypothesis import given, strategies as st, settings as hypothesis_settings, HealthCheck
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi import UploadFile

from app.services.upload_processor import UploadProcessor
from app.services.answer_sheet_service import AnswerSheetService
from app.core.database import Base
from app.models.answer_sheet import AnswerSheet


# Hypothesis strategies for generating test data
ALLOWED_MIME_TYPES = ["image/jpeg", "image/png", "application/pdf"]

# Windows reserved names that should be excluded
WINDOWS_RESERVED_NAMES = {
    "CON", "PRN", "AUX", "NUL", "COM1", "COM2", "COM3", "COM4", "COM5", 
    "COM6", "COM7", "COM8", "COM9", "LPT1", "LPT2", "LPT3", "LPT4", 
    "LPT5", "LPT6", "LPT7", "LPT8", "LPT9"
}


@st.composite
def student_file_data(draw):
    """Generate student ID and file data"""
    # Generate student ID (excluding Windows reserved names)
    while True:
        student_id = draw(st.text(
            min_size=1, 
            max_size=20, 
            alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'))
        ))
        # Ensure it's not a Windows reserved name
        if student_id.upper() not in WINDOWS_RESERVED_NAMES and student_id:
            break
    
    # Generate file data
    mime_type = draw(st.sampled_from(ALLOWED_MIME_TYPES))
    filename = draw(st.text(
        min_size=1, 
        max_size=30, 
        alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd', 'Pc', 'Pd'))
    ))
    
    # Add appropriate extension based on MIME type
    if mime_type == "image/jpeg":
        filename = f"{filename}.jpg"
    elif mime_type == "image/png":
        filename = f"{filename}.png"
    elif mime_type == "application/pdf":
        filename = f"{filename}.pdf"
    
    # Generate small file content (within size limits)
    content_size = draw(st.integers(min_value=100, max_value=5000))
    content = draw(st.binary(min_size=content_size, max_size=content_size))
    
    return {
        "student_id": student_id,
        "filename": filename,
        "content": content,
        "mime_type": mime_type
    }


class TestStudentAssociationPersistence:
    """Test student association persistence property"""
    
    @given(student_file_data())
    @hypothesis_settings(suppress_health_check=[HealthCheck.function_scoped_fixture], max_examples=100, deadline=None)
    def test_student_association_persistence_property(self, file_data: dict):
        """
        Property 5: Student Association Persistence
        For any uploaded answer sheet with a provided student ID, 
        the system should maintain the association between the file and student ID 
        throughout all processing stages.
        Validates: Requirements 2.2
        """
        # Create temporary database
        db_fd, db_path = tempfile.mkstemp(suffix='.db')
        os.close(db_fd)
        
        # Create temporary upload directory
        with tempfile.TemporaryDirectory() as temp_upload_dir:
            try:
                # Create engine and session
                engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
                TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
                
                # Create tables
                Base.metadata.create_all(bind=engine)
                
                # Create session
                db_session = TestingSessionLocal()
                
                try:
                    # Create upload processor with temporary directory
                    upload_processor = UploadProcessor(upload_dir=temp_upload_dir)
                    
                    # Create mock UploadFile
                    file_obj = io.BytesIO(file_data["content"])
                    upload_file = UploadFile(
                        filename=file_data["filename"],
                        file=file_obj,
                        headers={"content-type": file_data["mime_type"]}
                    )
                    
                    # Save file using upload processor
                    import asyncio
                    file_metadata = asyncio.run(upload_processor.save_file(upload_file, file_data["student_id"]))
                    
                    # Verify student ID is in metadata
                    assert file_metadata["student_id"] == file_data["student_id"], \
                        "Student ID should be preserved in file metadata"
                    
                    # Verify file was saved in student-specific directory
                    assert file_data["student_id"] in file_metadata["file_path"], \
                        "File path should contain student ID directory"
                    
                    # Create answer sheet service and save to database
                    service = AnswerSheetService(db_session)
                    
                    # Reset file object for re-reading
                    file_obj = io.BytesIO(file_data["content"])
                    upload_file = UploadFile(
                        filename=file_data["filename"],
                        file=file_obj,
                        headers={"content-type": file_data["mime_type"]}
                    )
                    
                    # Upload answer sheet
                    answer_sheet = asyncio.run(service.upload_answer_sheet(file_data["student_id"], upload_file))
                    
                    # Verify student ID is preserved in database
                    assert answer_sheet.student_id == file_data["student_id"], \
                        "Student ID should be preserved in database record"
                    
                    # Retrieve answer sheet from database
                    retrieved_sheet = service.get_answer_sheet(answer_sheet.id)
                    
                    # Verify student ID persists after retrieval
                    assert retrieved_sheet is not None, "Answer sheet should be retrievable"
                    assert retrieved_sheet.student_id == file_data["student_id"], \
                        "Student ID should persist after database retrieval"
                    
                    # Verify we can query by student ID
                    student_sheets = service.get_answer_sheets(student_id=file_data["student_id"])
                    assert len(student_sheets) > 0, "Should be able to query by student ID"
                    assert any(sheet.student_id == file_data["student_id"] for sheet in student_sheets), \
                        "Queried sheets should have correct student ID"
                    
                    # Verify file metadata can be retrieved and still has student ID
                    retrieved_metadata = upload_processor.get_file_metadata(file_metadata["file_path"])
                    assert retrieved_metadata is not None, "File metadata should be retrievable"
                    assert retrieved_metadata["student_id"] == file_data["student_id"], \
                        "Student ID should persist in file metadata"
                    
                    # Verify student files can be listed
                    student_files = upload_processor.get_student_files(file_data["student_id"])
                    assert len(student_files) > 0, "Should be able to list student files"
                    assert all(f["student_id"] == file_data["student_id"] for f in student_files), \
                        "All listed files should have correct student ID"
                
                finally:
                    db_session.close()
                    
            finally:
                # Cleanup database
                try:
                    os.unlink(db_path)
                except (OSError, PermissionError):
                    pass  # Ignore cleanup errors
