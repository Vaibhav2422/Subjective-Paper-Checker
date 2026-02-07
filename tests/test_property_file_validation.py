"""
Property test for file type validation
Feature: ai-answer-evaluation, Property 4: File Type Validation
"""
import pytest
import tempfile
import io
from hypothesis import given, strategies as st, settings as hypothesis_settings, HealthCheck
from fastapi import UploadFile, HTTPException

from app.services.upload_processor import UploadProcessor
from app.core.config import settings


# Hypothesis strategies for generating test data
ALLOWED_MIME_TYPES = ["image/jpeg", "image/png", "application/pdf"]
DISALLOWED_MIME_TYPES = [
    "text/plain", "text/html", "application/json", "application/xml",
    "video/mp4", "audio/mpeg", "application/zip", "text/csv",
    "application/msword", "application/vnd.ms-excel"
]


@st.composite
def allowed_file_data(draw):
    """Generate file data with allowed MIME types"""
    mime_type = draw(st.sampled_from(ALLOWED_MIME_TYPES))
    filename = draw(st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd', 'Pc', 'Pd'))))
    
    # Add appropriate extension based on MIME type
    if mime_type == "image/jpeg":
        filename = f"{filename}.jpg"
    elif mime_type == "image/png":
        filename = f"{filename}.png"
    elif mime_type == "application/pdf":
        filename = f"{filename}.pdf"
    
    # Generate small file content (within size limits)
    content_size = draw(st.integers(min_value=1, max_value=1024))  # Small files for testing
    content = draw(st.binary(min_size=content_size, max_size=content_size))
    
    return {
        "filename": filename,
        "content": content,
        "mime_type": mime_type
    }


@st.composite
def disallowed_file_data(draw):
    """Generate file data with disallowed MIME types"""
    mime_type = draw(st.sampled_from(DISALLOWED_MIME_TYPES))
    filename = draw(st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd', 'Pc', 'Pd'))))
    
    # Add generic extension
    filename = f"{filename}.txt"
    
    # Generate small file content
    content_size = draw(st.integers(min_value=1, max_value=1024))
    content = draw(st.binary(min_size=content_size, max_size=content_size))
    
    return {
        "filename": filename,
        "content": content,
        "mime_type": mime_type
    }


class TestFileTypeValidation:
    """Test file type validation property"""
    
    @given(allowed_file_data())
    @hypothesis_settings(suppress_health_check=[HealthCheck.function_scoped_fixture], max_examples=100, deadline=None)
    def test_allowed_file_types_accepted(self, file_data: dict):
        """
        Property 4: File Type Validation (Positive Case)
        For any file upload with allowed extensions (PNG, JPG, PDF), 
        the system should accept the file.
        Validates: Requirements 2.1
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create upload processor with temporary directory
            processor = UploadProcessor(upload_dir=temp_dir)
            
            # Create mock UploadFile with content_type
            file_obj = io.BytesIO(file_data["content"])
            upload_file = UploadFile(
                filename=file_data["filename"],
                file=file_obj,
                headers={"content-type": file_data["mime_type"]}
            )
            
            # Validate file type - should not raise exception
            try:
                result = processor.validate_file_type(upload_file)
                assert result is True, "Validation should return True for allowed file types"
            except HTTPException:
                pytest.fail(f"Should accept file type {file_data['mime_type']}")
    
    @given(disallowed_file_data())
    @hypothesis_settings(suppress_health_check=[HealthCheck.function_scoped_fixture], max_examples=100, deadline=None)
    def test_disallowed_file_types_rejected(self, file_data: dict):
        """
        Property 4: File Type Validation (Negative Case)
        For any file upload with disallowed file types, 
        the system should reject the file with appropriate error messages.
        Validates: Requirements 2.1
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create upload processor with temporary directory
            processor = UploadProcessor(upload_dir=temp_dir)
            
            # Create mock UploadFile with content_type
            file_obj = io.BytesIO(file_data["content"])
            upload_file = UploadFile(
                filename=file_data["filename"],
                file=file_obj,
                headers={"content-type": file_data["mime_type"]}
            )
            
            # Validate file type - should raise HTTPException
            with pytest.raises(HTTPException) as exc_info:
                processor.validate_file_type(upload_file)
            
            # Verify the exception details
            assert exc_info.value.status_code == 400, "Should return 400 Bad Request"
            assert "not allowed" in str(exc_info.value.detail).lower(), "Error message should mention file type not allowed"
            assert file_data["mime_type"] in str(exc_info.value.detail), "Error message should include the rejected MIME type"
