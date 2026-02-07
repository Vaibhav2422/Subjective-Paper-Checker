"""
Application configuration settings
"""
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings"""
    
    # Project info
    PROJECT_NAME: str = "AI-Assisted Subjective Answer Paper Evaluation System"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    
    # Database
    DATABASE_URL: str = Field(
        default="sqlite:///./evaluation_system.db",
        description="Database URL"
    )
    
    # File storage
    UPLOAD_DIR: str = Field(default="uploads", description="Upload directory")
    MAX_FILE_SIZE: int = Field(default=10 * 1024 * 1024, description="Max file size in bytes (10MB)")
    ALLOWED_FILE_TYPES: list = Field(
        default=["image/jpeg", "image/png", "application/pdf"],
        description="Allowed file MIME types"
    )
    
    # OCR settings
    TESSERACT_PATH: Optional[str] = Field(default=None, description="Path to Tesseract executable")
    
    # ML model settings
    SENTENCE_BERT_MODEL: str = Field(
        default="all-MiniLM-L6-v2",
        description="Sentence-BERT model name"
    )
    
    # Evaluation thresholds
    HIGH_SIMILARITY_THRESHOLD: float = Field(default=0.8, description="High similarity threshold")
    LOW_SIMILARITY_THRESHOLD: float = Field(default=0.6, description="Low similarity threshold")
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()