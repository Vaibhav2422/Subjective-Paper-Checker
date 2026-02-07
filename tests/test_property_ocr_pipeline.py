"""
Property test for OCR pipeline execution
Feature: ai-answer-evaluation, Property 6: OCR Pipeline Execution
"""
import pytest
import tempfile
import os
import numpy as np
import cv2
from pathlib import Path
from hypothesis import given, strategies as st, settings as hypothesis_settings, HealthCheck, assume
from PIL import Image
from unittest.mock import patch, MagicMock

from app.services.ocr_service import OCREngine, ImagePreprocessor, OCRResult, OCRValidationError


# Hypothesis strategies for generating test images
@st.composite
def valid_image_data(draw):
    """Generate valid image data for OCR testing"""
    # Generate image dimensions (minimum 100x100 as per validation)
    width = draw(st.integers(min_value=100, max_value=500))
    height = draw(st.integers(min_value=100, max_value=500))
    
    # Generate image type
    image_format = draw(st.sampled_from(['PNG', 'JPEG']))
    
    # Generate pixel values (grayscale for simplicity)
    # Create a simple pattern to ensure some structure
    pixel_values = draw(st.integers(min_value=0, max_value=255))
    
    return {
        "width": width,
        "height": height,
        "format": image_format,
        "base_pixel_value": pixel_values
    }


def create_test_image(image_data: dict, temp_dir: str) -> str:
    """
    Create a test image file from image data
    
    Args:
        image_data: Dictionary with image parameters
        temp_dir: Temporary directory to save the image
        
    Returns:
        Path to the created image file
    """
    # Create a simple grayscale image with some structure
    width = image_data["width"]
    height = image_data["height"]
    base_value = image_data["base_pixel_value"]
    
    # Create image with gradient pattern to ensure some structure
    image = np.zeros((height, width), dtype=np.uint8)
    for i in range(height):
        for j in range(width):
            # Create a gradient pattern
            image[i, j] = (base_value + i + j) % 256
    
    # Add some text-like patterns (horizontal lines)
    for i in range(10, height - 10, 30):
        cv2.line(image, (10, i), (width - 10, i), 0, 2)
    
    # Save image
    extension = 'png' if image_data["format"] == 'PNG' else 'jpg'
    image_path = os.path.join(temp_dir, f"test_image.{extension}")
    cv2.imwrite(image_path, image)
    
    return image_path


def create_mock_ocr_engine():
    """Create a mock OCR engine that doesn't load heavy models"""
    with patch('app.services.ocr_service.OCREngine._initialize_engines'):
        engine = OCREngine()
        # Set Tesseract as available (lightweight)
        engine._tesseract_available = True
        engine._trocr_available = False
        return engine


class TestOCRPipelineExecution:
    """Test OCR pipeline execution property"""
    
    @given(valid_image_data())
    @hypothesis_settings(
        suppress_health_check=[HealthCheck.function_scoped_fixture], 
        max_examples=100, 
        deadline=None
    )
    def test_ocr_pipeline_produces_result_or_error(self, image_data: dict):
        """
        Property 6: OCR Pipeline Execution
        For any valid image input, the OCR engine should successfully preprocess 
        the image using OpenCV and extract text using TrOCR or Tesseract, 
        producing a non-empty result or appropriate error message.
        Validates: Requirements 2.3, 2.4
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create test image
            image_path = create_test_image(image_data, temp_dir)
            
            # Verify image was created
            assert os.path.exists(image_path), "Test image should be created"
            
            # Create mock OCR engine to avoid loading heavy models
            ocr_engine = create_mock_ocr_engine()
            
            # Test preprocessing pipeline
            try:
                preprocessed = ocr_engine.preprocess_image(image_path)
                
                # Verify preprocessing produces valid output
                assert preprocessed is not None, "Preprocessing should produce output"
                assert isinstance(preprocessed, np.ndarray), "Preprocessed output should be numpy array"
                assert preprocessed.shape[0] > 0 and preprocessed.shape[1] > 0, "Preprocessed image should have valid dimensions"
                
            except Exception as e:
                pytest.fail(f"Preprocessing should not fail for valid images: {e}")
            
            # Test full OCR extraction
            # Mock Tesseract to avoid actual OCR processing in property tests
            with patch('pytesseract.image_to_string') as mock_image_to_string, \
                 patch('pytesseract.image_to_data') as mock_image_to_data:
                # Mock Tesseract responses
                mock_image_to_string.return_value = "Sample extracted text"
                mock_image_to_data.return_value = {
                    'conf': ['95', '90', '85']
                }
                
                try:
                    result = ocr_engine.extract_text(image_path, use_preprocessing=True)
                    
                    # Verify result structure
                    assert isinstance(result, OCRResult), "Should return OCRResult object"
                    assert hasattr(result, 'text'), "Result should have text attribute"
                    assert hasattr(result, 'confidence'), "Result should have confidence attribute"
                    assert hasattr(result, 'processing_time'), "Result should have processing_time attribute"
                    assert hasattr(result, 'engine_used'), "Result should have engine_used attribute"
                    
                    # Verify result values
                    assert isinstance(result.text, str), "Text should be a string"
                    assert 0.0 <= result.confidence <= 1.0, "Confidence should be between 0 and 1"
                    assert result.processing_time >= 0, "Processing time should be non-negative"
                    assert result.engine_used in ["TrOCR", "Tesseract"], "Engine should be TrOCR or Tesseract"
                    
                    # Verify quality metrics are present
                    assert result.quality_metrics is not None, "Quality metrics should be present"
                    assert "quality_score" in result.quality_metrics, "Quality score should be in metrics"
                    
                except RuntimeError as e:
                    # If no OCR engine is available, that's acceptable
                    error_msg = str(e).lower()
                    assert "no ocr engine" in error_msg or "not available" in error_msg, \
                        f"RuntimeError should indicate OCR engine unavailability: {e}"
                except ValueError as e:
                    # If image validation fails, error message should be clear
                    error_msg = str(e).lower()
                    assert "validation" in error_msg or "quality" in error_msg or "dimensions" in error_msg, \
                        f"ValueError should provide clear error message: {e}"
    
    @given(valid_image_data())
    @hypothesis_settings(
        suppress_health_check=[HealthCheck.function_scoped_fixture], 
        max_examples=100, 
        deadline=None
    )
    def test_preprocessing_steps_execute(self, image_data: dict):
        """
        Property 6: OCR Pipeline Execution (Preprocessing Steps)
        For any valid image, all preprocessing steps (noise reduction, 
        contrast enhancement, skew correction, binarization) should execute 
        without errors.
        Validates: Requirements 2.3
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create test image
            image_path = create_test_image(image_data, temp_dir)
            
            # Initialize preprocessor
            preprocessor = ImagePreprocessor()
            
            # Load image
            image = preprocessor._load_image(image_path)
            assert image is not None, "Image should load successfully"
            
            # Test each preprocessing step individually
            try:
                # Noise reduction
                denoised = preprocessor._reduce_noise(image)
                assert denoised is not None, "Noise reduction should produce output"
                assert denoised.shape == image.shape, "Denoised image should have same dimensions"
                
                # Contrast enhancement
                enhanced = preprocessor._enhance_contrast(denoised)
                assert enhanced is not None, "Contrast enhancement should produce output"
                assert enhanced.shape == denoised.shape, "Enhanced image should have same dimensions"
                
                # Skew correction
                corrected = preprocessor._correct_skew(enhanced)
                assert corrected is not None, "Skew correction should produce output"
                # Note: dimensions may change slightly due to rotation
                
                # Binarization
                binarized = preprocessor._binarize(corrected)
                assert binarized is not None, "Binarization should produce output"
                
                # Verify final output is binary (only 0 and 255 values)
                unique_values = np.unique(binarized)
                assert len(unique_values) <= 2, "Binarized image should have at most 2 unique values"
                
            except Exception as e:
                pytest.fail(f"Preprocessing steps should not fail: {e}")
    
    @given(valid_image_data())
    @hypothesis_settings(
        suppress_health_check=[HealthCheck.function_scoped_fixture], 
        max_examples=100, 
        deadline=None
    )
    def test_image_quality_assessment(self, image_data: dict):
        """
        Property 6: OCR Pipeline Execution (Quality Assessment)
        For any valid image, quality assessment should produce valid metrics.
        Validates: Requirements 2.3
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create test image
            image_path = create_test_image(image_data, temp_dir)
            
            # Create mock OCR engine
            ocr_engine = create_mock_ocr_engine()
            
            # Assess image quality
            quality = ocr_engine.assess_image_quality(image_path)
            
            # Verify quality metrics structure
            assert isinstance(quality, dict), "Quality assessment should return dictionary"
            assert "sharpness" in quality, "Should include sharpness metric"
            assert "brightness" in quality, "Should include brightness metric"
            assert "contrast" in quality, "Should include contrast metric"
            assert "quality_score" in quality, "Should include overall quality score"
            assert "is_acceptable" in quality, "Should include acceptability flag"
            
            # Verify metric values are valid
            assert quality["sharpness"] >= 0, "Sharpness should be non-negative"
            assert 0 <= quality["brightness"] <= 255, "Brightness should be in valid range"
            assert quality["contrast"] >= 0, "Contrast should be non-negative"
            assert 0.0 <= quality["quality_score"] <= 1.0, "Quality score should be between 0 and 1"
            assert quality["is_acceptable"] in [True, False], "Acceptability should be boolean"
    
    def test_invalid_image_handling(self):
        """
        Property 6: OCR Pipeline Execution (Error Handling)
        For invalid images, the OCR engine should provide clear error messages.
        Validates: Requirements 2.3, 2.4
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            # Test with non-existent file
            ocr_engine = create_mock_ocr_engine()
            
            non_existent_path = os.path.join(temp_dir, "non_existent.png")
            
            with pytest.raises(OCRValidationError) as exc_info:
                ocr_engine.extract_text(non_existent_path)
            
            error_msg = str(exc_info.value).lower()
            assert "validation" in error_msg or "failed" in error_msg, \
                "Error message should indicate validation failure"
    
    def test_small_image_rejection(self):
        """
        Property 6: OCR Pipeline Execution (Dimension Validation)
        For images smaller than minimum dimensions (100x100), 
        the system should reject them with clear error messages.
        Validates: Requirements 2.3
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create a small image (below minimum)
            small_image = np.zeros((50, 50), dtype=np.uint8)
            image_path = os.path.join(temp_dir, "small_image.png")
            cv2.imwrite(image_path, small_image)
            
            # Create mock OCR engine
            ocr_engine = create_mock_ocr_engine()
            
            # Attempt to process small image
            with pytest.raises(OCRValidationError) as exc_info:
                ocr_engine.extract_text(image_path)
            
            error_msg = str(exc_info.value).lower()
            assert "dimensions" in error_msg or "small" in error_msg, \
                "Error message should mention dimension issues"
