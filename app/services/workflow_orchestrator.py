"""
Workflow orchestrator for complete end-to-end processing
Integrates: Upload → OCR → Segmentation → Evaluation → Results
"""
import json
import logging
from typing import Dict, Optional
from sqlalchemy.orm import Session

from app.models.answer_sheet import AnswerSheet, ProcessingStatus
from app.models.evaluation import Evaluation, QuestionEvaluation
from app.services.ocr_service import get_ocr_service
from app.services.answer_segmentation_service import get_answer_segmenter
from app.services.evaluation_service import get_evaluation_service
from app.services.explanation_service import get_explanation_generator
from app.services.rubric_service import RubricService

logger = logging.getLogger(__name__)


class WorkflowOrchestrator:
    """Orchestrates the complete evaluation workflow"""
    
    def __init__(self, db: Session):
        self.db = db
        self.ocr_service = get_ocr_service()
        self.segmenter = get_answer_segmenter()
        self.evaluation_service = get_evaluation_service()
        self.explanation_generator = get_explanation_generator()
        self.rubric_service = RubricService(db)
    
    async def process_answer_sheet(self, answer_sheet_id: str, rubric_id: str) -> Dict:
        """
        Process a complete answer sheet through the entire workflow
        
        Args:
            answer_sheet_id: ID of the uploaded answer sheet
            rubric_id: ID of the rubric to use for evaluation
            
        Returns:
            Dictionary with processing results and evaluation data
        """
        logger.info(f"Starting workflow for answer sheet {answer_sheet_id} with rubric {rubric_id}")
        
        try:
            # Get answer sheet from database
            answer_sheet = self.db.query(AnswerSheet).filter(
                AnswerSheet.id == answer_sheet_id
            ).first()
            
            if not answer_sheet:
                raise ValueError(f"Answer sheet {answer_sheet_id} not found")
            
            # Get rubric from database
            rubric = self.rubric_service.get_rubric(rubric_id)
            if not rubric:
                raise ValueError(f"Rubric {rubric_id} not found")
            
            # Step 1: OCR Processing
            logger.info("Step 1: OCR Processing")
            answer_sheet.ocr_status = ProcessingStatus.PROCESSING
            self.db.commit()
            
            # Use extract_text method which returns OCRResult object
            ocr_result = self.ocr_service.extract_text(answer_sheet.file_path)
            
            if not ocr_result or not ocr_result.text:
                answer_sheet.ocr_status = ProcessingStatus.FAILED
                answer_sheet.status = ProcessingStatus.FAILED
                answer_sheet.error_message = "OCR processing failed - no text extracted"
                self.db.commit()
                raise ValueError("OCR processing failed - no text extracted")
            
            extracted_text = ocr_result.text
            answer_sheet.ocr_text = extracted_text
            answer_sheet.ocr_confidence = int(ocr_result.confidence * 100)  # Convert to percentage
            answer_sheet.ocr_status = ProcessingStatus.COMPLETED
            self.db.commit()
            
            logger.info(f"OCR completed: {len(extracted_text)} characters extracted")
            
            # Step 2: Answer Segmentation
            logger.info("Step 2: Answer Segmentation")
            answer_sheet.segmentation_status = ProcessingStatus.PROCESSING
            self.db.commit()
            
            segmentation_result = self.segmenter.segment_answers(extracted_text)
            
            if not segmentation_result or not segmentation_result.get('segments'):
                answer_sheet.segmentation_status = ProcessingStatus.FAILED
                answer_sheet.status = ProcessingStatus.FAILED
                self.db.commit()
                raise ValueError("Answer segmentation failed")
            
            segmented_answers = segmentation_result['segments']
            answer_sheet.segmented_answers = json.dumps(segmented_answers)  # Store as JSON string
            answer_sheet.segmentation_confidence = segmentation_result.get('confidence', 0.0)
            answer_sheet.segmentation_status = ProcessingStatus.COMPLETED
            self.db.commit()
            
            logger.info(f"Segmentation completed: {len(segmented_answers)} answers found")
            
            # Step 3: Evaluation
            logger.info("Step 3: Evaluation")
            answer_sheet.evaluation_status = ProcessingStatus.PROCESSING
            self.db.commit()
            
            # Prepare questions data for evaluation
            questions_data = []
            for question in rubric.questions:
                key_points_data = [
                    {
                        'id': str(kp.id),
                        'description': kp.description,
                        'marks': kp.marks,
                        'keywords': kp.keywords
                    }
                    for kp in question.key_points
                ]
                
                questions_data.append({
                    'id': str(question.id),
                    'question_number': question.question_number,
                    'max_marks': question.max_marks,
                    'key_points': key_points_data
                })
            
            # Evaluate the answer sheet
            evaluation_result = self.evaluation_service.evaluate_answer_sheet(
                answer_sheet_id=answer_sheet_id,
                rubric_id=rubric_id,
                segmented_answers=segmented_answers,
                questions=questions_data
            )
            
            # Step 4: Save Evaluation Results
            logger.info("Step 4: Saving Evaluation Results")
            
            # Create evaluation record
            db_evaluation = Evaluation(
                answer_sheet_id=answer_sheet_id,
                rubric_id=rubric_id,
                total_marks=evaluation_result.total_marks,
                max_marks=evaluation_result.max_marks
            )
            self.db.add(db_evaluation)
            self.db.flush()  # Get the evaluation ID
            
            # Create question evaluation records
            for question_result in evaluation_result.question_results:
                student_answer = segmented_answers.get(question_result.question_number, "")
                
                # Generate explanation
                explanation = self.explanation_generator.generate_explanation(
                    question_result.to_dict(),
                    student_answer
                )
                
                db_question_eval = QuestionEvaluation(
                    evaluation_id=db_evaluation.id,
                    question_id=question_result.question_id,
                    question_number=question_result.question_number,
                    student_answer=student_answer,
                    marks_awarded=question_result.total_marks,
                    ai_marks=question_result.total_marks,
                    max_marks=question_result.max_marks,
                    explanation=explanation,
                    key_point_scores=question_result.to_dict()
                )
                self.db.add(db_question_eval)
            
            # Update answer sheet status
            answer_sheet.evaluation_status = ProcessingStatus.COMPLETED
            answer_sheet.status = ProcessingStatus.COMPLETED
            self.db.commit()
            
            logger.info(f"Workflow completed successfully: {evaluation_result.total_marks}/{evaluation_result.max_marks} marks")
            
            return {
                'success': True,
                'answer_sheet_id': answer_sheet_id,
                'evaluation_id': str(db_evaluation.id),
                'total_marks': evaluation_result.total_marks,
                'max_marks': evaluation_result.max_marks,
                'ocr_confidence': answer_sheet.ocr_confidence,
                'segmentation_confidence': answer_sheet.segmentation_confidence
            }
            
        except Exception as e:
            logger.error(f"Workflow failed: {str(e)}", exc_info=True)
            
            # Update answer sheet status to failed
            answer_sheet = self.db.query(AnswerSheet).filter(
                AnswerSheet.id == answer_sheet_id
            ).first()
            
            if answer_sheet:
                answer_sheet.status = ProcessingStatus.FAILED
                answer_sheet.error_message = str(e)
                self.db.commit()
            
            return {
                'success': False,
                'error': str(e),
                'answer_sheet_id': answer_sheet_id
            }
    
    def get_processing_status(self, answer_sheet_id: str) -> Dict:
        """
        Get the current processing status of an answer sheet
        
        Args:
            answer_sheet_id: ID of the answer sheet
            
        Returns:
            Dictionary with status information
        """
        answer_sheet = self.db.query(AnswerSheet).filter(
            AnswerSheet.id == answer_sheet_id
        ).first()
        
        if not answer_sheet:
            return {'error': 'Answer sheet not found'}
        
        return {
            'answer_sheet_id': answer_sheet_id,
            'student_id': answer_sheet.student_id,
            'status': answer_sheet.status.value if answer_sheet.status else 'unknown',
            'ocr_status': answer_sheet.ocr_status.value if answer_sheet.ocr_status else 'pending',
            'segmentation_status': answer_sheet.segmentation_status.value if answer_sheet.segmentation_status else 'pending',
            'evaluation_status': answer_sheet.evaluation_status.value if answer_sheet.evaluation_status else 'pending',
            'error_message': answer_sheet.error_message
        }


def get_workflow_orchestrator(db: Session) -> WorkflowOrchestrator:
    """Get a workflow orchestrator instance"""
    return WorkflowOrchestrator(db)
