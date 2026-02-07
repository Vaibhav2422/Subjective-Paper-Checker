"""
Upload processor for file validation and storage
"""
import os
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any
from fastapi import UploadFile, HTTPException, status

from app.core.config import settings


class UploadProcessor:
    """
    Handles file upload processing, validation, and storage with organized directory structure.
    Implements file type validation and student ID association with metadata tracking.
    """
    
    def __init__(self, upload_dir: Optional[str] = None):
        """
        Initialize the upload processor
        
        Args:
            upload_dir: Optional custom upload directory (defaults to settings.UPLOAD_DIR)
        """
        self.upload_dir = Path(upload_dir or settings.UPLOAD_DIR)
        self._ensure_upload_directory()
    
    def _ensure_upload_directory(self) -> None:
        """Ensure the upload directory exists"""
        self.upload_dir.mkdir(parents=True, exist_ok=True)
    
    def validate_file_type(self, file: UploadFile) -> bool:
        """
        Validate that the uploaded file type is allowed
        
        Args:
            file: The uploaded file
            
        Returns:
            True if file type is valid
            
        Raises:
            HTTPException: If file type is not allowed
        """
        if file.content_type not in settings.ALLOWED_FILE_TYPES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File type '{file.content_type}' is not allowed. Allowed types: {', '.join(settings.ALLOWED_FILE_TYPES)}"
            )
        return True
    
    def validate_file_size(self, file_content: bytes) -> bool:
        """
        Validate that the file size is within limits
        
        Args:
            file_content: The file content as bytes
            
        Returns:
            True if file size is valid
            
        Raises:
            HTTPException: If file size exceeds maximum
        """
        if len(file_content) > settings.MAX_FILE_SIZE:
            max_size_mb = settings.MAX_FILE_SIZE / (1024 * 1024)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File size exceeds maximum allowed size of {max_size_mb:.2f}MB"
            )
        return True
    
    def get_student_directory(self, student_id: str) -> Path:
        """
        Get or create the directory for a specific student
        
        Args:
            student_id: The student identifier
            
        Returns:
            Path to the student's directory
        """
        student_dir = self.upload_dir / student_id
        student_dir.mkdir(parents=True, exist_ok=True)
        return student_dir
    
    def generate_unique_filename(self, original_filename: str, student_id: str) -> str:
        """
        Generate a unique filename to prevent collisions
        
        Args:
            original_filename: The original filename
            student_id: The student identifier
            
        Returns:
            Unique filename with timestamp and UUID
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_extension = Path(original_filename).suffix
        unique_id = str(uuid.uuid4())[:8]
        return f"{student_id}_{timestamp}_{unique_id}{file_extension}"
    
    async def save_file(
        self, 
        file: UploadFile, 
        student_id: str
    ) -> Dict[str, Any]:
        """
        Save an uploaded file with validation and metadata tracking
        
        Args:
            file: The uploaded file
            student_id: The student identifier
            
        Returns:
            Dictionary containing file metadata:
                - file_path: Path where file was saved
                - original_filename: Original filename
                - file_size: Size in bytes
                - mime_type: MIME type of the file
                - student_id: Associated student ID
                - upload_time: Timestamp of upload
                
        Raises:
            HTTPException: If validation fails
        """
        # Validate file type
        self.validate_file_type(file)
        
        # Read file content
        file_content = await file.read()
        
        # Validate file size
        self.validate_file_size(file_content)
        
        # Get student directory
        student_dir = self.get_student_directory(student_id)
        
        # Generate unique filename
        unique_filename = self.generate_unique_filename(file.filename, student_id)
        file_path = student_dir / unique_filename
        
        # Save file
        with open(file_path, "wb") as buffer:
            buffer.write(file_content)
        
        # Create metadata
        metadata = {
            "file_path": str(file_path),
            "original_filename": file.filename,
            "file_size": len(file_content),
            "mime_type": file.content_type,
            "student_id": student_id,
            "upload_time": datetime.now().isoformat()
        }
        
        # Save metadata to JSON file
        self._save_metadata(student_dir, unique_filename, metadata)
        
        return metadata
    
    def _save_metadata(self, student_dir: Path, filename: str, metadata: Dict[str, Any]) -> None:
        """
        Save file metadata to a JSON file in the student directory
        
        Args:
            student_dir: The student's directory
            filename: The filename
            metadata: Metadata dictionary to save
        """
        metadata_file = student_dir / f"{filename}.metadata.json"
        with open(metadata_file, "w") as f:
            json.dump(metadata, f, indent=2)
    
    def get_file_metadata(self, file_path: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve metadata for a saved file
        
        Args:
            file_path: Path to the file
            
        Returns:
            Metadata dictionary or None if not found
        """
        metadata_file = Path(f"{file_path}.metadata.json")
        if not metadata_file.exists():
            return None
        
        with open(metadata_file, "r") as f:
            return json.load(f)
    
    def delete_file(self, file_path: str) -> bool:
        """
        Delete a file and its metadata
        
        Args:
            file_path: Path to the file to delete
            
        Returns:
            True if deletion was successful, False otherwise
        """
        file_path_obj = Path(file_path)
        metadata_file = Path(f"{file_path}.metadata.json")
        
        success = True
        
        # Delete main file
        if file_path_obj.exists():
            try:
                file_path_obj.unlink()
            except Exception:
                success = False
        
        # Delete metadata file
        if metadata_file.exists():
            try:
                metadata_file.unlink()
            except Exception:
                success = False
        
        return success
    
    def get_student_files(self, student_id: str) -> list[Dict[str, Any]]:
        """
        Get all files for a specific student
        
        Args:
            student_id: The student identifier
            
        Returns:
            List of metadata dictionaries for all student files
        """
        student_dir = self.upload_dir / student_id
        if not student_dir.exists():
            return []
        
        files_metadata = []
        for metadata_file in student_dir.glob("*.metadata.json"):
            with open(metadata_file, "r") as f:
                files_metadata.append(json.load(f))
        
        return files_metadata
