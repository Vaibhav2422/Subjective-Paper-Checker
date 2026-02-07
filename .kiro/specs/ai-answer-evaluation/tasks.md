# Implementation Plan: AI-Assisted Subjective Answer Paper Evaluation System

## Overview

This implementation plan breaks down the AI-assisted evaluation system into discrete coding tasks that build incrementally. Each task focuses on implementing specific components while ensuring integration with previously built functionality. The plan emphasizes early validation through testing and includes checkpoints for user feedback.

## Tasks

- [x] 1. Set up project structure and core dependencies
  - Create FastAPI project structure with proper directory organization
  - Set up virtual environment and install core dependencies (FastAPI, SQLAlchemy, Pydantic)
  - Configure database connection and basic settings
  - Create base models and database initialization
  - _Requirements: 7.1, 8.1_

- [x] 1.1 Write property test for project setup
  - **Property 22: System Restart Data Integrity**
  - **Validates: Requirements 8.4**

- [x] 2. Implement rubric management system
  - [x] 2.1 Create rubric data models and database schema
    - Implement Rubric, Question, and KeyPoint Pydantic models
    - Create SQLAlchemy database models with relationships
    - Set up database migrations for rubric tables
    - _Requirements: 1.2, 1.3, 8.1_

  - [x] 2.2 Write property test for rubric data completeness
    - **Property 1: Rubric Data Completeness**
    - **Validates: Requirements 1.2, 1.3, 8.1**

  - [x] 2.3 Implement rubric validation logic
    - Create validation functions for rubric data integrity
    - Implement marks validation (key points ≤ max marks)
    - Add unique identifier generation for rubrics
    - _Requirements: 1.5_

  - [x] 2.4 Write property test for rubric validation
    - **Property 2: Rubric Validation Enforcement**
    - **Validates: Requirements 1.5**

  - [x] 2.5 Create rubric management API endpoints
    - Implement POST /api/rubrics for rubric creation
    - Implement GET /api/rubrics for listing all rubrics
    - Implement GET /api/rubrics/{id} for specific rubric retrieval
    - Implement PUT and DELETE endpoints for rubric management
    - _Requirements: 1.2, 1.4_

  - [x] 2.6 Write property test for rubric retrieval
    - **Property 3: Rubric Retrieval Completeness**
    - **Validates: Requirements 1.4**

- [x] 3. Checkpoint - Ensure rubric management works
  - Ensure all tests pass, ask the user if questions arise.

- [x] 4. Implement file upload and processing system
  - [x] 4.1 Create upload processor and file validation
    - Implement UploadProcessor class with file type validation
    - Create file storage system with organized directory structure
    - Add student ID association and metadata tracking
    - _Requirements: 2.1, 2.2_

  - [x] 4.2 Write property test for file validation
    - **Property 4: File Type Validation**
    - **Validates: Requirements 2.1**

  - [x] 4.3 Write property test for student association
    - **Property 5: Student Association Persistence**
    - **Validates: Requirements 2.2**

  - [x] 4.4 Create upload API endpoints
    - Implement POST /api/upload for answer sheet upload
    - Implement GET /api/uploads/{id}/status for processing status
    - Add file handling and error management
    - _Requirements: 2.1, 2.2_

- [x] 5. Implement OCR engine with preprocessing
  - [x] 5.1 Create OpenCV preprocessing pipeline
    - Implement image preprocessing functions (noise reduction, contrast enhancement)
    - Add skew correction and binarization algorithms
    - Create image quality assessment and validation
    - _Requirements: 2.3_

  - [x] 5.2 Implement OCR text extraction
    - Set up TrOCR model integration for handwritten text
    - Add Tesseract fallback configuration
    - Implement confidence scoring and quality metrics
    - _Requirements: 2.4_

  - [x] 5.3 Write property test for OCR pipeline
    - **Property 6: OCR Pipeline Execution**
    - **Validates: Requirements 2.3, 2.4**

  - [x] 5.4 Add OCR error handling and recovery
    - Implement error detection and clear error messaging
    - Add retry mechanisms and fallback strategies
    - Create re-upload functionality for failed processing
    - _Requirements: 2.5_

  - [x] 5.5 Write property test for OCR error handling
    - **Property 7: OCR Error Handling**
    - **Validates: Requirements 2.5**

- [x] 6. Implement answer segmentation system
  - [x] 6.1 Create question number detection
    - Implement regex patterns for various question number formats
    - Add confidence scoring for detected question numbers
    - Create validation logic for detected patterns
    - _Requirements: 3.1_

  - [x] 6.2 Write property test for question detection
    - **Property 8: Question Number Detection**
    - **Validates: Requirements 3.1**

  - [x] 6.3 Implement answer segmentation logic
    - Create text splitting algorithm based on question boundaries
    - Add support for unordered answers and edge cases
    - Implement duplicate detection and filtering
    - _Requirements: 3.2, 3.3, 3.4_

  - [x] 6.4 Write property test for segmentation correctness
    - **Property 9: Answer Segmentation Correctness**
    - **Validates: Requirements 3.2**

  - [x] 6.5 Write property test for unordered handling
    - **Property 10: Unordered Answer Handling**
    - **Validates: Requirements 3.3**

  - [x] 6.6 Write property test for duplicate filtering
    - **Property 11: Duplicate Answer Filtering**
    - **Validates: Requirements 3.4**

  - [x] 6.7 Add manual segmentation fallback
    - Implement detection of segmentation failures
    - Create manual segmentation interface support
    - Add confidence reporting for segmentation quality
    - _Requirements: 3.5_

  - [x] 6.8 Write property test for segmentation fallback
    - **Property 12: Segmentation Fallback Detection**
    - **Validates: Requirements 3.5**

- [x] 7. Checkpoint - Ensure OCR and segmentation work
  - Ensure all tests pass, ask the user if questions arise.

- [x] 8. Implement semantic evaluation engine
  - [x] 8.1 Set up Sentence-BERT integration
    - Install and configure sentence-transformers library
    - Load pre-trained Sentence-BERT model (all-MiniLM-L6-v2)
    - Create embedding generation and similarity calculation functions
    - _Requirements: 4.2_

  - [x] 8.2 Write property test for similarity calculation
    - **Property 14: Semantic Similarity Calculation**
    - **Validates: Requirements 4.2**

  - [x] 8.3 Implement evaluation logic and marking algorithm
    - Create answer-to-keypoint comparison system
    - Implement proportional marking based on similarity thresholds
    - Add support for partial marking and zero-mark conditions
    - _Requirements: 4.1, 4.3, 4.4, 4.5_

  - [x] 8.4 Write property test for evaluation coverage
    - **Property 13: Evaluation Coverage Completeness**
    - **Validates: Requirements 4.1**

  - [x] 8.5 Write property test for proportional marking
    - **Property 15: Proportional Marking Logic**
    - **Validates: Requirements 4.3, 4.4, 4.5**

  - [x] 8.6 Create evaluation result aggregation
    - Implement per-question mark calculation
    - Add total score computation and validation
    - Create evaluation result data structures
    - _Requirements: 4.1, 6.1, 6.2_

  - [x] 8.7 Write property test for results calculation
    - **Property 18: Results Calculation Accuracy**
    - **Validates: Requirements 6.1, 6.2**

- [x] 9. Implement explanation generation system
  - [x] 9.1 Create explanation generator
    - Implement detailed explanation generation for mark decisions
    - Add similarity score reporting and missing point identification
    - Create text highlighting for matched answer portions
    - _Requirements: 5.1, 5.2, 5.3, 5.4_

  - [x] 9.2 Write property test for explanation completeness
    - **Property 16: Explanation Generation Completeness**
    - **Validates: Requirements 5.1, 5.2, 5.3**

  - [x] 9.3 Write property test for answer matching
    - **Property 17: Answer Matching Identification**
    - **Validates: Requirements 5.4**

  - [x] 9.4 Implement comprehensive feedback system
    - Create per-question feedback generation
    - Add overall evaluation summary and insights
    - Implement feedback formatting and presentation logic
    - _Requirements: 6.3_

  - [x] 9.5 Write property test for feedback generation
    - **Property 19: Comprehensive Feedback Generation**
    - **Validates: Requirements 6.3**

- [x] 10. Implement results dashboard and manual override system
  - [x] 10.1 Create results data models and storage
    - Implement evaluation result database models
    - Add support for storing both AI and manual marks
    - Create result persistence and retrieval functions
    - _Requirements: 6.4, 6.5, 8.2, 8.3_

  - [x] 10.2 Write property test for manual override persistence
    - **Property 20: Manual Override Persistence**
    - **Validates: Requirements 6.4, 6.5**

  - [x] 10.3 Write property test for processing data persistence
    - **Property 21: Processing Data Persistence**
    - **Validates: Requirements 8.2, 8.3**

  - [x] 10.4 Create results dashboard API endpoints
    - Implement GET /api/results/{id} for evaluation results
    - Add PUT /api/results/{id}/override for manual mark adjustments
    - Create result export and formatting endpoints
    - _Requirements: 6.1, 6.2, 6.4_

- [x] 11. Implement data integrity and persistence validation
  - [x] 11.1 Add comprehensive data validation
    - Implement referential integrity checks
    - Add data consistency validation across all models
    - Create data corruption prevention mechanisms
    - _Requirements: 8.5_

  - [x] 11.2 Write property test for data consistency
    - **Property 23: Data Consistency Validation**
    - **Validates: Requirements 8.5**

- [x] 12. Create web interface and API integration
  - [x] 12.1 Set up FastAPI application with dark mode UI
    - Create HTML templates with dark mode styling
    - Implement rubric management web interface
    - Add upload interface and processing status display
    - _Requirements: 7.2_

  - [x] 12.2 Integrate all components into complete workflow
    - Wire together upload → OCR → segmentation → evaluation → results pipeline
    - Add error handling and user feedback throughout the workflow
    - Implement complete end-to-end processing
    - _Requirements: All requirements integration_

- [x] 13. Final checkpoint and system validation
  - Ensure all tests pass, ask the user if questions arise.
  - Verify complete end-to-end functionality
  - Validate all requirements are met

## Notes

- All tasks are now required for comprehensive validation from the start
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation and user feedback
- Property tests validate universal correctness properties using Hypothesis
- Unit tests validate specific examples and edge cases
- The implementation follows a modular approach allowing independent component development