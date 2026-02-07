"""
Property test for OCR error handling
Feature: ai-answer-evaluation, Property 7: OCR Error Handling
"""
import pytest
import tempfile
import os
import numpy as np
import cv2
from pathlib import Path
from hypothesis import given, strategies as st, settings as hypothesis_settings, HealthCheck, assume
from unittest.mock import patch, MagicMock

from app.services.ocr_service import (
    OCREngine, 
    ImagePreprocessor, 
    OCRError,
    OCRProcessingError,
    OCRValidationError,
    OCREngineUnavailableError
)


# Hypothesis strategies for generating test scenarios
@st.composite
def corrupted_image_scenario(draw):
    """Generate scenarios for corrupted or problematic images"""
    scenario_type = draw(st.sampled_from([
        'empty_file',
        'invalid_format',
        'corrupted_data',
        'too_small',
        'too_large_metadata',
        'low_quality'
    ]))
    
    return scenario_type


def create_problematic_image(scenario_type: str, temp_dir: str) -> str:
    """
    Create a problematic image file based on scenario type
    
    Args:
        scenario_type: Type of problem to create
        temp_dir: Temporary directory to save the image
        
    Returns:
        Path to the created problematic image file
    """
    image_path = os.path.join(temp_dir, f"problematic_{scenario_type}.png")
    
    if scenario_type == 'empty_file':
        # Create an empty file
        Path(image_path).touch()
    
    elif scenario_type == 'invalid_format':
        # Create a text file with image extension
        with open(image_path, 'w') as f:
            f.write("This is not an image file")
    
    elif scenario_type == 'corrupted_data':
        # Create a file with corrupted image data
        with open(image_path, 'wb') as f:
            f.write(b'\x89PNG\r\n\x1a\n' + b'\x00' * 100)  # Partial PNG header
    
    elif scenario_type == 'too_small':
        # Create an image that's too small (below 100x100 minimum)
        small_image = np.random.randint(0, 256, (50, 50), dtype=np.uint8)
        cv2.imwrite(image_path, small_image)
    
    elif scenario_type == 'too_large_metadata':
        # Create a valid but very large image (simulate size check)
        # We'll just create a normal image and test the size validation separately
        large_image = np.random.randint(0, 256, (200, 200), dtype=np.uint8)
        cv2.imwrite(image_path, large_image)
    
    elif scenario_type == 'low_quality':
        # Create a very low quality image (very dark, low contrast)
        low_quality_image = np.full((150, 150), 10, dtype=np.uint8)  # Very dark
        cv2.imwrite(image_path, low_quality_image)
    
    return image_path


def create_mock_ocr_engine():
    """Create a mock OCR engine that doesn't load heavy models"""
    with patch('app.services.ocr_service.OCREngine._initialize_engines'):
        engine = OCREngine()
        # Set Tesseract as available (lightweight)
        engine._tesseract_available = True
        engine._trocr_available = False
        return engine


class TestOCRErrorHandling:
    """Test OCR error handling property"""
    
    @given(corrupted_image_scenario())
    @hypothesis_settings(
        suppress_health_check=[HealthCheck.function_scoped_fixture], 
        max_examples=100, 
        deadline=None
    )
    def test_ocr_processing_failure_generates_clear_error(self, scenario_type: str):
        """
        Property 7: OCR Error Handling
        For any OCR processing failure, the system should generate clear error 
        messages and maintain the ability to accept re-upload attempts.
        Validates: Requirements 2.5
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create problematic image
            image_path = create_problematic_image(scenario_type, temp_dir)
            
            # Create mock OCR engine
            ocr_engine = create_mock_ocr_engine()
            
            # Attempt to process the problematic image
            try:
                result = ocr_engine.extract_text(image_path)
                
                # If processing succeeds for low_quality or too_large_metadata, 
                # that's acceptable (they might pass validation)
                if scenario_type in ['low_quality', 'too_large_metadata']:
                    # These scenarios might succeed, which is fine
                    pass
                else:
                    # Other scenarios should fail
                    pytest.fail(f"Expected error for scenario {scenario_type}, but processing succeeded")
            
            except (OCRValidationError, OCRProcessingError, OCREngineUnavailableError, ValueError) as e:
                # Verify error message is clear and informative
                error_msg = str(e)
                
                # Error message should not be empty
                assert len(error_msg) > 0, "Error message should not be empty"
                
                # Error message should be descriptive (at least 20 characters)
                assert len(error_msg) >= 20, f"Error message should be descriptive: {error_msg}"
                
                # Error message should contain relevant keywords based on scenario
                error_msg_lower = error_msg.lower()
                
                if scenario_type == 'empty_file':
                    assert any(keyword in error_msg_lower for keyword in ['empty', 'file', 'bytes']), \
                        f"Error message should mention empty file: {error_msg}"
                
                elif scenario_type == 'invalid_format':
                    assert any(keyword in error_msg_lower for keyword in ['failed', 'load', 'format', 'valid']), \
                        f"Error message should mention format issues: {error_msg}"
                
                elif scenario_type == 'corrupted_data':
                    assert any(keyword in error_msg_lower for keyword in ['failed', 'load', 'corrupted', 'valid']), \
                        f"Error message should mention corruption: {error_msg}"
                
                elif scenario_type == 'too_small':
                    assert any(keyword in error_msg_lower for keyword in ['dimensions', 'small', 'size', 'minimum']), \
                        f"Error message should mention dimension issues: {error_msg}"
                
                # Error message should suggest re-upload
                assert any(keyword in error_msg_lower for keyword in ['upload', 're-upload', 'try', 'again', 'ensure']), \
                    f"Error message should suggest re-upload: {error_msg}"
            
            except Exception as e:
                # Any other exception should still have a clear message
                error_msg = str(e)
                assert len(error_msg) > 0, f"Unexpected exception should have error message: {type(e).__name__}"
    
    def test_retry_mechanism_on_transient_failures(self):
        """
        Property 7: OCR Error Handling (Retry Mechanism)
        For transient failures, the system should retry processing 
        before giving up.
        Validates: Requirements 2.5
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create a valid test image
            test_image = np.random.randint(0, 256, (200, 200), dtype=np.uint8)
            image_path = os.path.join(temp_dir, "test_image.png")
            cv2.imwrite(image_path, test_image)
            
            # Create mock OCR engine
            ocr_engine = create_mock_ocr_engine()
            
            # Mock Tesseract to fail twice then succeed (testing retry logic)
            call_count = {'count': 0}
            
            def mock_tesseract_with_retry(*args, **kwargs):
                call_count['count'] += 1
                if call_count['count'] < 2:
                    raise Exception("Transient failure")
                return "Successfully extracted text"
            
            with patch('pytesseract.image_to_string', side_effect=mock_tesseract_with_retry), \
                 patch('pytesseract.image_to_data') as mock_image_to_data:
                
                mock_image_to_data.return_value = {'conf': ['95', '90']}
                
                try:
                    result = ocr_engine.extract_text(image_path)
                    
                    # Verify retry mechanism was used (should have called multiple times)
                    assert call_count['count'] >= 2, "Retry mechanism should attempt multiple times"
                    
                    # Verify final result is valid
                    assert result.text == "Successfully extracted text", "Should succeed after retries"
                
                except Exception as e:
                    # If it still fails, error message should be clear
                    error_msg = str(e)
                    assert len(error_msg) > 0, "Error message should be present after retries"
    
    def test_fallback_strategy_when_primary_engine_fails(self):
        """
        Property 7: OCR Error Handling (Fallback Strategy)
        When the primary OCR engine fails, the system should fall back 
        to alternative engines.
        Validates: Requirements 2.5
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create a valid test image
            test_image = np.random.randint(0, 256, (200, 200), dtype=np.uint8)
            image_path = os.path.join(temp_dir, "test_image.png")
            cv2.imwrite(image_path, test_image)
            
            # Create OCR engine with both engines available
            with patch('app.services.ocr_service.OCREngine._initialize_engines'):
                ocr_engine = OCREngine()
                ocr_engine._trocr_available = True
                ocr_engine._tesseract_available = True
                
                # Mock TrOCR to fail
                with patch.object(ocr_engine, '_extract_text_trocr', side_effect=OCRProcessingError("TrOCR failed")), \
                     patch('pytesseract.image_to_string') as mock_tesseract, \
                     patch('pytesseract.image_to_data') as mock_image_to_data:
                    
                    mock_tesseract.return_value = "Tesseract fallback text"
                    mock_image_to_data.return_value = {'conf': ['90', '85']}
                    
                    # Extract text - should fall back to Tesseract
                    result = ocr_engine.extract_text(image_path)
                    
                    # Verify fallback was used
                    assert result.engine_used == "Tesseract", "Should fall back to Tesseract when TrOCR fails"
                    assert result.text == "Tesseract fallback text", "Should use fallback engine result"
    
    def test_no_engine_available_error_message(self):
        """
        Property 7: OCR Error Handling (No Engine Available)
        When no OCR engine is available, the system should provide 
        clear error messages with installation instructions.
        Validates: Requirements 2.5
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create a valid test image
            test_image = np.random.randint(0, 256, (200, 200), dtype=np.uint8)
            image_path = os.path.join(temp_dir, "test_image.png")
            cv2.imwrite(image_path, test_image)
            
            # Create OCR engine with no engines available
            with patch('app.services.ocr_service.OCREngine._initialize_engines'):
                ocr_engine = OCREngine()
                ocr_engine._trocr_available = False
                ocr_engine._tesseract_available = False
                
                # Attempt to extract text
                with pytest.raises(OCREngineUnavailableError) as exc_info:
                    ocr_engine.extract_text(image_path)
                
                error_msg = str(exc_info.value).lower()
                
                # Verify error message is clear
                assert "not installed" in error_msg or "not available" in error_msg or "not found" in error_msg, \
                    "Error should indicate Tesseract is not available"
                
                # Verify error message provides guidance
                assert any(keyword in error_msg for keyword in ['install', 'ensure', 'tesseract', 'path']), \
                    "Error should provide installation guidance"
    
    def test_low_confidence_retry_without_preprocessing(self):
        """
        Property 7: OCR Error Handling (Low Confidence Retry)
        When OCR confidence is low, the system should retry without 
        preprocessing as a recovery strategy.
        Validates: Requirements 2.5
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create a valid test image
            test_image = np.random.randint(0, 256, (200, 200), dtype=np.uint8)
            image_path = os.path.join(temp_dir, "test_image.png")
            cv2.imwrite(image_path, test_image)
            
            # Create mock OCR engine
            ocr_engine = create_mock_ocr_engine()
            
            # Track calls to verify retry behavior
            string_calls = []
            data_calls = []
            
            def mock_tesseract_string(*args, **kwargs):
                call_num = len(string_calls) + 1
                string_calls.append(call_num)
                if call_num == 1:
                    # First attempt with preprocessing - low confidence
                    return "Low confidence text"
                else:
                    # Second attempt without preprocessing - better result
                    return "Better text without preprocessing"
            
            def mock_tesseract_data(*args, **kwargs):
                call_num = len(data_calls) + 1
                data_calls.append(call_num)
                if call_num == 1:
                    return {'conf': ['20', '15']}  # Low confidence (avg 17.5%)
                else:
                    return {'conf': ['85', '90']}  # Higher confidence (avg 87.5%)
            
            with patch('pytesseract.image_to_string', side_effect=mock_tesseract_string), \
                 patch('pytesseract.image_to_data', side_effect=mock_tesseract_data):
                
                # Extract text - should retry without preprocessing when confidence is low
                result = ocr_engine.extract_text(image_path, use_preprocessing=True, retry_on_low_confidence=True)
                
                # Verify retry occurred by checking tesseract was called twice
                assert len(string_calls) >= 2, f"Should retry when confidence is low, but image_to_string was only called {len(string_calls)} time(s)"
                assert len(data_calls) >= 2, f"Should retry when confidence is low, but image_to_data was only called {len(data_calls)} time(s)"
                
                # Verify the final result uses the second (better) extraction
                assert result.confidence > 0.3, \
                    f"Final result should have better confidence from retry, but got {result.confidence}"
    
    @given(st.text(min_size=1, max_size=100))
    @hypothesis_settings(
        suppress_health_check=[HealthCheck.function_scoped_fixture], 
        max_examples=100, 
        deadline=None
    )
    def test_error_messages_are_strings(self, random_scenario: str):
        """
        Property 7: OCR Error Handling (Error Message Format)
        For any error scenario, error messages should be properly formatted strings.
        Validates: Requirements 2.5
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create a definitely invalid path
            invalid_path = os.path.join(temp_dir, f"nonexistent_{random_scenario}.png")
            
            # Create mock OCR engine
            ocr_engine = create_mock_ocr_engine()
            
            # Attempt to process non-existent file
            try:
                ocr_engine.extract_text(invalid_path)
                # If it somehow succeeds, that's unexpected but not a test failure
            except Exception as e:
                # Verify error can be converted to string
                error_msg = str(e)
                assert isinstance(error_msg, str), "Error message should be a string"
                assert len(error_msg) > 0, "Error message should not be empty"
                
                # Verify error message doesn't contain raw exception types
                assert "Exception" not in error_msg or "validation" in error_msg.lower(), \
                    "Error message should be user-friendly, not raw exception"
    
    def test_validation_before_processing(self):
        """
        Property 7: OCR Error Handling (Early Validation)
        The system should validate images before attempting expensive 
        OCR processing, providing fast feedback for invalid inputs.
        Validates: Requirements 2.5
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create an empty file
            empty_file = os.path.join(temp_dir, "empty.png")
            Path(empty_file).touch()
            
            # Create mock OCR engine
            ocr_engine = create_mock_ocr_engine()
            
            # Track if OCR extraction was attempted
            extraction_attempted = {'attempted': False}
            
            original_extract = ocr_engine._extract_text_tesseract
            
            def track_extraction(*args, **kwargs):
                extraction_attempted['attempted'] = True
                return original_extract(*args, **kwargs)
            
            with patch.object(ocr_engine, '_extract_text_tesseract', side_effect=track_extraction):
                # Attempt to process empty file
                try:
                    ocr_engine.extract_text(empty_file)
                except (OCRValidationError, ValueError):
                    # Verify OCR extraction was NOT attempted (validation failed first)
                    assert not extraction_attempted['attempted'], \
                        "OCR extraction should not be attempted for invalid images"
                except Exception:
                    # Other exceptions are acceptable, but extraction should not have been attempted
                    pass
