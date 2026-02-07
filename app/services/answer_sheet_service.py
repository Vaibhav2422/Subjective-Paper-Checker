"""
Answer sheet service for business logic
"""
import os
import shutil
from typing import List, Optional
from pathlib import Path
from fastapi import UploadFile, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.answer_sheet import AnswerSheet, ProcessingStatus
from app.schemas.answer_sheet import AnswerSheetCreate
from app.services.upload_processor import UploadProcessor


class AnswerSheetService:
    """Service class for answer sheet operations"""
    
    def __init__(self, db: Session):
        self.db = db
        self.upload_processor = UploadProcessor()
    
    async def upload_answer_sheet(self, student_id: str, file: UploadFile) -> AnswerSheet:
        """Upload and save an answer sheet"""
        # Use upload processor to save file with validation
        file_metadata = await self.upload_processor.save_file(file, student_id)
        
        # Create database record
        answer_sheet_data = AnswerSheetCreate(
            student_id=student_id,
            file_path=file_metadata["file_path"],
            original_filename=file_metadata["original_filename"],
            file_size=file_metadata["file_size"],
            mime_type=file_metadata["mime_type"]
        )
        
        db_answer_sheet = AnswerSheet(**answer_sheet_data.dict())
        self.db.add(db_answer_sheet)
        self.db.commit()
        self.db.refresh(db_answer_sheet)
        
        return db_answer_sheet
    
    def get_answer_sheets(
        self, 
        skip: int = 0, 
        limit: int = 100, 
        student_id: Optional[str] = None
    ) -> List[AnswerSheet]:
        """Get answer sheets with optional filtering"""
        query = self.db.query(AnswerSheet)
        
        if student_id:
            query = query.filter(AnswerSheet.student_id == student_id)
        
        return query.offset(skip).limit(limit).all()
    
    def get_answer_sheet(self, answer_sheet_id: str) -> Optional[AnswerSheet]:
        """Get a specific answer sheet by ID"""
        return self.db.query(AnswerSheet).filter(AnswerSheet.id == answer_sheet_id).first()
    
    def delete_answer_sheet(self, answer_sheet_id: str) -> bool:
        """Delete an answer sheet and its file"""
        db_answer_sheet = self.get_answer_sheet(answer_sheet_id)
        if not db_answer_sheet:
            return False
        
        # Delete file using upload processor
        self.upload_processor.delete_file(db_answer_sheet.file_path)
        
        # Delete database record
        self.db.delete(db_answer_sheet)
        self.db.commit()
        return True
    
    def update_processing_status(self, answer_sheet_id: str, status: ProcessingStatus) -> bool:
        """Update the processing status of an answer sheet"""
        db_answer_sheet = self.get_answer_sheet(answer_sheet_id)
        if not db_answer_sheet:
            return False
        
        db_answer_sheet.status = status
        self.db.commit()
        return True