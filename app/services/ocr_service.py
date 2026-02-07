"""
OCR service for text extraction from handwritten answer sheets
"""
import cv2
import numpy as np
from pathlib import Path
from typing import Optional, Dict, Any, Tuple, List
from PIL import Image
import logging
import time
from functools import wraps

logger = logging.getLogger(__name__)


class OCRError(Exception):
    """Base exception for OCR-related errors"""
    pass


class OCRProcessingError(OCRError):
    """Exception raised when OCR processing fails"""
    pass


class OCRValidationError(OCRError):
    """Exception raised when image validation fails"""
    pass


class OCREngineUnavailableError(OCRError):
    """Exception raised when no OCR engine is available"""
    pass


def retry_on_failure(max_retries: int = 2, delay: float = 1.0):
    """
    Decorator to retry a function on failure
    
    Args:
        max_retries: Maximum number of retry attempts
        delay: Delay between retries in seconds
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt < max_retries:
                        logger.warning(f"Attempt {attempt + 1} failed: {e}. Retrying in {delay}s...")
                        time.sleep(delay)
                    else:
                        logger.error(f"All {max_retries + 1} attempts failed")
            raise last_exception
        return wrapper
    return decorator


class ImagePreprocessor:
    """
    Handles image preprocessing using OpenCV for better OCR accuracy.
    Implements noise reduction, contrast enhancement, skew correction, and binarization.
    """
    
    def __init__(self):
        """Initialize the image preprocessor"""
        self.quality_threshold = 0.5  # Minimum quality score for acceptable images
    
    def preprocess_image(self, image_path: str) -> np.ndarray:
        """
        Complete preprocessing pipeline for an image
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Preprocessed image as numpy array
            
        Raises:
            ValueError: If image cannot be loaded or processed
        """
        # Load image
        image = self._load_image(image_path)
        
        # Apply preprocessing steps
        image = self._reduce_noise(image)
        image = self._enhance_contrast(image)
        image = self._correct_skew(image)
        image = self._binarize(image)
        
        return image
    
    def _load_image(self, image_path: str) -> np.ndarray:
        """
        Load an image from file
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Image as numpy array
            
        Raises:
            OCRValidationError: If image cannot be loaded
        """
        try:
            image = cv2.imread(str(image_path))
            if image is None:
                raise OCRValidationError(
                    f"Failed to load image from {image_path}. "
                    "Please ensure the file exists and is a valid image format (PNG, JPG, JPEG)."
                )
            
            # Convert to grayscale if needed
            if len(image.shape) == 3:
                image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            return image
        except OCRValidationError:
            raise
        except Exception as e:
            raise OCRValidationError(
                f"Error loading image from {image_path}: {str(e)}. "
                "Please check the file format and permissions."
            )
    
    def _reduce_noise(self, image: np.ndarray) -> np.ndarray:
        """
        Reduce noise using Gaussian blur
        
        Args:
            image: Input image
            
        Returns:
            Denoised image
        """
        # Apply Gaussian blur with 5x5 kernel
        return cv2.GaussianBlur(image, (5, 5), 0)
    
    def _enhance_contrast(self, image: np.ndarray) -> np.ndarray:
        """
        Enhance contrast using CLAHE (Contrast Limited Adaptive Histogram Equalization)
        
        Args:
            image: Input image
            
        Returns:
            Contrast-enhanced image
        """
        # Create CLAHE object
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        return clahe.apply(image)
    
    def _correct_skew(self, image: np.ndarray) -> np.ndarray:
        """
        Correct skew using Hough transform
        
        Args:
            image: Input image
            
        Returns:
            Skew-corrected image
        """
        # Detect edges
        edges = cv2.Canny(image, 50, 150, apertureSize=3)
        
        # Detect lines using Hough transform
        lines = cv2.HoughLines(edges, 1, np.pi / 180, 200)
        
        if lines is None or len(lines) == 0:
            # No lines detected, return original image
            return image
        
        # Calculate average angle
        angles = []
        for line in lines:
            rho, theta = line[0]
            angle = np.degrees(theta) - 90
            if -45 < angle < 45:  # Only consider reasonable angles
                angles.append(angle)
        
        if not angles:
            return image
        
        # Calculate median angle
        median_angle = np.median(angles)
        
        # Only correct if angle is significant (> 0.5 degrees)
        if abs(median_angle) < 0.5:
            return image
        
        # Rotate image to correct skew
        (h, w) = image.shape[:2]
        center = (w // 2, h // 2)
        rotation_matrix = cv2.getRotationMatrix2D(center, median_angle, 1.0)
        rotated = cv2.warpAffine(
            image, 
            rotation_matrix, 
            (w, h),
            flags=cv2.INTER_CUBIC,
            borderMode=cv2.BORDER_REPLICATE
        )
        
        return rotated
    
    def _binarize(self, image: np.ndarray) -> np.ndarray:
        """
        Binarize image using adaptive thresholding
        
        Args:
            image: Input image
            
        Returns:
            Binarized image
        """
        # Apply adaptive thresholding
        binary = cv2.adaptiveThreshold(
            image,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            11,  # Block size
            2    # Constant subtracted from mean
        )
        
        return binary
    
    def assess_image_quality(self, image: np.ndarray) -> Dict[str, Any]:
        """
        Assess the quality of an image
        
        Args:
            image: Input image
            
        Returns:
            Dictionary containing quality metrics:
                - sharpness: Laplacian variance (higher is sharper)
                - brightness: Mean pixel value
                - contrast: Standard deviation of pixel values
                - quality_score: Overall quality score (0-1)
                - is_acceptable: Whether quality meets threshold
        """
        # Calculate sharpness using Laplacian variance
        laplacian = cv2.Laplacian(image, cv2.CV_64F)
        sharpness = laplacian.var()
        
        # Calculate brightness
        brightness = image.mean()
        
        # Calculate contrast
        contrast = image.std()
        
        # Normalize metrics to 0-1 range
        # These thresholds are empirically determined
        sharpness_score = min(sharpness / 500.0, 1.0)
        brightness_score = 1.0 - abs(brightness - 127.5) / 127.5  # Optimal brightness is mid-range
        contrast_score = min(contrast / 75.0, 1.0)
        
        # Calculate overall quality score (weighted average)
        quality_score = (
            0.4 * sharpness_score +
            0.3 * brightness_score +
            0.3 * contrast_score
        )
        
        return {
            "sharpness": float(sharpness),
            "brightness": float(brightness),
            "contrast": float(contrast),
            "quality_score": float(quality_score),
            "is_acceptable": quality_score >= self.quality_threshold
        }
    
    def validate_image(self, image_path: str) -> Tuple[bool, Optional[str]]:
        """
        Validate that an image is suitable for OCR processing
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        try:
            # Check if file exists
            if not Path(image_path).exists():
                return False, f"Image file not found: {image_path}. Please ensure the file path is correct."
            
            # Check file size
            file_size = Path(image_path).stat().st_size
            if file_size == 0:
                return False, "Image file is empty (0 bytes). Please upload a valid image file."
            
            # Maximum file size: 50MB
            max_size = 50 * 1024 * 1024
            if file_size > max_size:
                return False, f"Image file is too large ({file_size / (1024*1024):.1f}MB). Maximum size is 50MB."
            
            # Load image
            image = self._load_image(image_path)
            
            # Check image dimensions
            height, width = image.shape[:2]
            if height < 100 or width < 100:
                return False, (
                    f"Image dimensions too small ({width}x{height} pixels). "
                    "Minimum required dimensions are 100x100 pixels. "
                    "Please upload a higher resolution image."
                )
            
            # Assess quality
            quality = self.assess_image_quality(image)
            if not quality["is_acceptable"]:
                return False, (
                    f"Image quality too low (quality score: {quality['quality_score']:.2f}, "
                    f"minimum required: {self.quality_threshold:.2f}). "
                    "Please ensure the image is clear, well-lit, and in focus. "
                    "Try rescanning with better lighting or a higher quality camera."
                )
            
            return True, None
            
        except OCRValidationError as e:
            return False, str(e)
        except Exception as e:
            return False, f"Image validation failed: {str(e)}. Please try uploading the image again."


class OCRResult:
    """Result from OCR text extraction"""
    
    def __init__(
        self,
        text: str,
        confidence: float,
        processing_time: float,
        engine_used: str,
        quality_metrics: Optional[Dict[str, Any]] = None
    ):
        self.text = text
        self.confidence = confidence
        self.processing_time = processing_time
        self.engine_used = engine_used
        self.quality_metrics = quality_metrics or {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "text": self.text,
            "confidence": self.confidence,
            "processing_time": self.processing_time,
            "engine_used": self.engine_used,
            "quality_metrics": self.quality_metrics
        }


class OCREngine:
    """
    OCR engine for extracting text from preprocessed images.
    Supports TrOCR for handwritten text with Tesseract fallback.
    """
    
    def __init__(self):
        """Initialize the OCR engine"""
        self.preprocessor = ImagePreprocessor()
        self._trocr_available = False
        self._tesseract_available = False
        self._trocr_processor = None
        self._trocr_model = None
        self._initialize_engines()
    
    def _initialize_engines(self):
        """Initialize OCR engines (Tesseract only)"""
        # Disable TrOCR - too slow
        self._trocr_available = False
        self._trocr_processor = None
        self._trocr_model = None
        
        # Try Tesseract - REQUIRED
        try:
            import pytesseract
            pytesseract.get_tesseract_version()
            self._tesseract_available = True
            logger.info("Tesseract initialized successfully")
        except Exception as e:
            logger.error(f"Tesseract not available: {e}")
            logger.error("CRITICAL: Tesseract OCR is required but not installed!")
            logger.error("Please install Tesseract from: https://github.com/UB-Mannheim/tesseract/wiki")
            logger.error("After installation, add Tesseract to your system PATH")
            self._tesseract_available = False
        
        logger.info(f"OCR initialized - Tesseract: {self._tesseract_available}")
    

    
    @retry_on_failure(max_retries=2, delay=0.5)
    def _extract_text_trocr(self, image: Image.Image) -> Tuple[str, float]:
        """
        Extract text using TrOCR with retry logic
        
        Args:
            image: PIL Image
            
        Returns:
            Tuple of (extracted_text, confidence_score)
            
        Raises:
            OCRProcessingError: If TrOCR extraction fails
        """
        if not self._trocr_available:
            raise OCREngineUnavailableError("TrOCR is not available")
        
        try:
            # Process image
            pixel_values = self._trocr_processor(image, return_tensors="pt").pixel_values
            
            # Generate text
            generated_ids = self._trocr_model.generate(pixel_values)
            generated_text = self._trocr_processor.batch_decode(generated_ids, skip_special_tokens=True)[0]
            
            # TrOCR doesn't provide confidence scores directly, so we estimate based on text length
            # A more sophisticated approach would analyze the model's output probabilities
            confidence = min(len(generated_text.strip()) / 10.0, 1.0) if generated_text.strip() else 0.0
            
            return generated_text, confidence
        except OCREngineUnavailableError:
            raise
        except Exception as e:
            raise OCRProcessingError(f"TrOCR text extraction failed: {str(e)}")
    
    @retry_on_failure(max_retries=2, delay=0.5)
    def _extract_text_tesseract(self, image: np.ndarray) -> Tuple[str, float]:
        """
        Extract text using Tesseract with retry logic
        
        Args:
            image: Image as numpy array
            
        Returns:
            Tuple of (extracted_text, confidence_score)
            
        Raises:
            OCRProcessingError: If Tesseract extraction fails
        """
        if not self._tesseract_available:
            raise OCREngineUnavailableError("Tesseract is not available")
        
        try:
            import pytesseract
            
            # Configure Tesseract for handwriting
            custom_config = r'--oem 3 --psm 6'
            
            # Extract text with confidence data
            data = pytesseract.image_to_data(image, config=custom_config, output_type=pytesseract.Output.DICT)
            
            # Extract text
            text = pytesseract.image_to_string(image, config=custom_config)
            
            # Calculate average confidence
            confidences = [int(conf) for conf in data['conf'] if conf != '-1']
            avg_confidence = sum(confidences) / len(confidences) / 100.0 if confidences else 0.0
            
            return text, avg_confidence
        except OCREngineUnavailableError:
            raise
        except Exception as e:
            raise OCRProcessingError(f"Tesseract text extraction failed: {str(e)}")
    
    def extract_text(self, image_path: str, use_preprocessing: bool = True, retry_on_low_confidence: bool = True) -> OCRResult:
        """
        Extract text from an image using Tesseract OCR
        
        Args:
            image_path: Path to the image file
            use_preprocessing: Whether to apply preprocessing (default: True)
            retry_on_low_confidence: Whether to retry with different settings if confidence is low (default: True)
            
        Returns:
            OCRResult containing extracted text and metadata
            
        Raises:
            OCRValidationError: If image validation fails
            OCREngineUnavailableError: If Tesseract is not available
            OCRProcessingError: If OCR processing fails
        """
        start_time = time.time()
        
        # Check if Tesseract is available FIRST (fail fast)
        if not self._tesseract_available:
            raise OCREngineUnavailableError(
                "Tesseract OCR is not installed or not found in system PATH.\n\n"
                "To install Tesseract:\n"
                "1. Download from: https://github.com/UB-Mannheim/tesseract/wiki\n"
                "2. Install to: C:\\Program Files\\Tesseract-OCR\n"
                "3. Add to system PATH environment variable\n"
                "4. Restart the application\n\n"
                "For detailed instructions, see TESSERACT_INSTALLATION_GUIDE.md in the project root."
            )
        
        # Validate image
        is_valid, error_msg = self.validate_image(image_path)
        if not is_valid:
            raise OCRValidationError(
                f"Image validation failed: {error_msg}\n"
                "Please re-upload a valid image file or try a different scan."
            )
        
        # Preprocess image
        try:
            if use_preprocessing:
                preprocessed = self.preprocess_image(image_path)
            else:
                preprocessed = self.preprocessor._load_image(image_path)
        except Exception as e:
            raise OCRProcessingError(f"Image preprocessing failed: {str(e)}")
        
        # Get quality metrics
        quality_metrics = {}
        try:
            quality_metrics = self.preprocessor.assess_image_quality(preprocessed)
        except:
            pass
        
        # Extract text using Tesseract
        try:
            text, confidence = self._extract_text_tesseract(preprocessed)
            processing_time = time.time() - start_time
            
            # If confidence is low and retry is enabled, try without preprocessing
            if retry_on_low_confidence and confidence < 0.3 and use_preprocessing:
                logger.info("Low confidence detected, retrying without preprocessing")
                return self.extract_text(image_path, use_preprocessing=False, retry_on_low_confidence=False)
            
            return OCRResult(
                text=text,
                confidence=confidence,
                processing_time=processing_time,
                engine_used="Tesseract",
                quality_metrics=quality_metrics
            )
        except OCREngineUnavailableError:
            raise
        except OCRProcessingError as e:
            raise OCRProcessingError(
                f"Tesseract OCR extraction failed: {str(e)}\n\n"
                "Please try:\n"
                "1. Re-uploading the image\n"
                "2. Ensuring the image is clear and well-lit\n"
                "3. Using a higher resolution scan\n"
                "4. Checking that the text is legible"
            )
        except Exception as e:
            raise OCRProcessingError(
                f"Unexpected OCR error: {str(e)}\n"
                "Please try re-uploading the image or contact support if the issue persists."
            )
    
    def get_confidence_score(self, ocr_result: OCRResult) -> float:
        """
        Get the confidence score from an OCR result
        
        Args:
            ocr_result: OCR result object
            
        Returns:
            Confidence score (0-1)
        """
        return ocr_result.confidence
    
    def is_engine_available(self, engine_name: str) -> bool:
        """
        Check if a specific OCR engine is available
        
        Args:
            engine_name: Name of the engine ("TrOCR" or "Tesseract")
            
        Returns:
            True if engine is available
        """
        if engine_name.lower() == "trocr":
            return self._trocr_available
        elif engine_name.lower() == "tesseract":
            return self._tesseract_available
        return False
    
    def preprocess_image(self, image_path: str) -> np.ndarray:
        """
        Preprocess an image for OCR
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Preprocessed image
        """
        return self.preprocessor.preprocess_image(image_path)
    
    def assess_image_quality(self, image_path: str) -> Dict[str, Any]:
        """
        Assess the quality of an image
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Quality assessment dictionary
        """
        image = self.preprocessor._load_image(image_path)
        return self.preprocessor.assess_image_quality(image)
    
    def validate_image(self, image_path: str) -> Tuple[bool, Optional[str]]:
        """
        Validate an image for OCR processing
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        return self.preprocessor.validate_image(image_path)


# Global instance for reuse
_ocr_engine = None


def get_ocr_service() -> OCREngine:
    """Get or create the global OCR engine instance"""
    global _ocr_engine
    if _ocr_engine is None:
        _ocr_engine = OCREngine()
    return _ocr_engine
