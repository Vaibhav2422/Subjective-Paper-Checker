# Requirements Document

## Introduction

The AI-assisted Subjective Answer Paper Evaluation System is designed to help teachers automatically evaluate handwritten subjective answers using predefined rubrics. The system processes scanned answer sheets, extracts text using OCR, segments answers by questions, and evaluates them against rubric criteria using semantic similarity. This is an MVP academic project focused on clarity, correctness, and modular design.

## Glossary

- **System**: The AI-assisted Subjective Answer Paper Evaluation System
- **Teacher**: The primary user who operates the system, creates rubrics, and reviews evaluations
- **Student**: The person whose handwritten answer sheets are being evaluated (does not directly use the system)
- **Rubric**: A predefined evaluation criteria containing questions, key points, marks allocation, and model answers
- **Answer_Sheet**: Scanned handwritten document containing student responses
- **OCR_Engine**: Optical Character Recognition component that converts handwritten text to digital text
- **Evaluation_Engine**: Component that compares student answers with rubric criteria using semantic similarity
- **Answer_Segmentation**: Process of detecting question numbers and splitting answers accordingly

## Requirements

### Requirement 1: Rubric Management

**User Story:** As a teacher, I want to create and manage evaluation rubrics, so that I can define consistent grading criteria for subjective answers.

#### Acceptance Criteria

1. WHEN a teacher accesses the rubric management page, THE System SHALL display a form for creating new rubrics
2. WHEN creating a rubric, THE System SHALL allow the teacher to define question text, maximum marks, key points, marks per key point, and model answers
3. WHEN a rubric is created, THE System SHALL store it in the database with a unique identifier
4. WHEN a teacher views existing rubrics, THE System SHALL display all previously created rubrics with options to edit or reuse
5. WHEN a rubric is saved, THE System SHALL validate that total key point marks do not exceed maximum marks for each question

### Requirement 2: Answer Sheet Processing

**User Story:** As a teacher, I want to upload scanned answer sheets, so that the system can process and evaluate student responses.

#### Acceptance Criteria

1. WHEN a teacher uploads an answer sheet, THE System SHALL accept image files (PNG, JPG) and PDF documents
2. WHEN an answer sheet is uploaded, THE System SHALL associate it with a student ID provided by the teacher
3. WHEN processing begins, THE OCR_Engine SHALL preprocess the image using OpenCV for better text recognition
4. WHEN preprocessing is complete, THE OCR_Engine SHALL extract handwritten text using TrOCR or Tesseract
5. WHEN OCR processing fails, THE System SHALL provide clear error messages and allow re-upload

### Requirement 3: Answer Segmentation

**User Story:** As a teacher, I want the system to automatically segment answers by question numbers, so that each answer can be evaluated against the correct rubric criteria.

#### Acceptance Criteria

1. WHEN text is extracted from answer sheets, THE Answer_Segmentation SHALL detect question numbers in the text
2. WHEN question numbers are detected, THE Answer_Segmentation SHALL split the text into separate answer segments
3. WHEN answers are provided in non-sequential order, THE Answer_Segmentation SHALL handle unordered answers correctly
4. WHEN duplicate answers for the same question are found, THE Answer_Segmentation SHALL ignore duplicates and process only the first occurrence
5. WHEN question numbers cannot be detected, THE System SHALL provide manual segmentation options for the teacher

### Requirement 4: Semantic Evaluation

**User Story:** As a teacher, I want the system to evaluate student answers against rubric criteria using semantic similarity, so that I can get accurate and fair assessments.

#### Acceptance Criteria

1. WHEN student answers are segmented, THE Evaluation_Engine SHALL compare each answer with corresponding rubric key points
2. WHEN comparing answers, THE Evaluation_Engine SHALL use Sentence-BERT for semantic similarity calculation
3. WHEN calculating marks, THE Evaluation_Engine SHALL support partial marking based on similarity scores
4. WHEN key points are partially matched, THE Evaluation_Engine SHALL award proportional marks based on semantic similarity
5. WHEN similarity scores are below a threshold, THE Evaluation_Engine SHALL award zero marks for that key point

### Requirement 5: Explanation Generation

**User Story:** As a teacher, I want to see detailed explanations for awarded marks, so that I can understand and verify the evaluation logic.

#### Acceptance Criteria

1. WHEN evaluation is complete, THE System SHALL display marks awarded for each key point
2. WHEN marks are deducted, THE System SHALL explain which key points were missing or partially matched
3. WHEN displaying explanations, THE System SHALL show the semantic similarity scores used for marking decisions
4. WHEN generating feedback, THE System SHALL highlight the specific parts of student answers that matched key points
5. WHEN explanations are generated, THE System SHALL maintain transparency in the evaluation logic without black-box decisions

### Requirement 6: Results Management

**User Story:** As a teacher, I want to view comprehensive evaluation results and make manual adjustments, so that I can ensure fair and accurate grading.

#### Acceptance Criteria

1. WHEN evaluation is complete, THE System SHALL display per-question marks in a results dashboard
2. WHEN showing results, THE System SHALL calculate and display the total score for the answer sheet
3. WHEN displaying feedback, THE System SHALL provide detailed explanations for each question's evaluation
4. WHEN results are displayed, THE System SHALL allow the teacher to manually override any marks
5. WHEN manual overrides are made, THE System SHALL save both original AI marks and teacher-adjusted marks

### Requirement 7: System Architecture

**User Story:** As a system architect, I want a modular and maintainable system design, so that the system is reliable and extensible.

#### Acceptance Criteria

1. THE System SHALL use Python with FastAPI for the backend implementation
2. THE System SHALL provide a simple web interface with dark mode only UI
3. THE System SHALL implement modular code architecture with clear separation of concerns
4. THE System SHALL maintain explainable logic throughout all evaluation processes
5. THE System SHALL be designed as an MVP academic project with focus on clarity and correctness

### Requirement 8: Data Persistence

**User Story:** As a teacher, I want my rubrics and evaluation results to be saved persistently, so that I can reuse rubrics and review past evaluations.

#### Acceptance Criteria

1. WHEN rubrics are created, THE System SHALL store them in a database for future reuse
2. WHEN answer sheets are processed, THE System SHALL save OCR results and evaluation data
3. WHEN evaluations are complete, THE System SHALL persist all results including marks, explanations, and manual overrides
4. WHEN the system is restarted, THE System SHALL maintain access to all previously stored data
5. WHEN data is stored, THE System SHALL ensure data integrity and prevent corruption