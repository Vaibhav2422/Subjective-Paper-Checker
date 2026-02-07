# Design Document: AI-Assisted Subjective Answer Paper Evaluation System

## Overview

The AI-assisted Subjective Answer Paper Evaluation System is a web-based application that automates the evaluation of handwritten subjective answers using predefined rubrics and semantic similarity analysis. The system follows a modular architecture with clear separation between OCR processing, answer segmentation, semantic evaluation, and result presentation.

## Architecture

### System Architecture Diagram

```mermaid
graph TB
    UI[Web Interface] --> API[FastAPI Backend]
    API --> RM[Rubric Manager]
    API --> UP[Upload Processor]
    API --> OCR[OCR Engine]
    API --> AS[Answer Segmenter]
    API --> EE[Evaluation Engine]
    API --> EG[Explanation Generator]
    API --> RD[Results Dashboard]
    
    RM --> DB[(Database)]
    UP --> FS[File Storage]
    OCR --> CV[OpenCV Preprocessor]
    OCR --> TR[TrOCR/Tesseract]
    EE --> SB[Sentence-BERT]
    
    DB --> RM
    DB --> EE
    DB --> RD
```

### Component Architecture

The system is organized into the following main components:

1. **Web Interface Layer**: Dark mode UI for teacher interactions
2. **API Layer**: FastAPI endpoints for all system operations
3. **Business Logic Layer**: Core processing components
4. **Data Layer**: Database and file storage management
5. **ML/AI Layer**: OCR and semantic similarity processing

## Components and Interfaces

### 1. Rubric Manager

**Purpose**: Manages creation, storage, and retrieval of evaluation rubrics.

**Key Classes**:
```python
class Rubric:
    id: str
    name: str
    questions: List[Question]
    created_at: datetime
    updated_at: datetime

class Question:
    question_number: int
    question_text: str
    max_marks: int
    key_points: List[KeyPoint]
    model_answer: str

class KeyPoint:
    description: str
    marks: int
    keywords: List[str]
```

**API Endpoints**:
- `POST /api/rubrics` - Create new rubric
- `GET /api/rubrics` - List all rubrics
- `GET /api/rubrics/{id}` - Get specific rubric
- `PUT /api/rubrics/{id}` - Update rubric
- `DELETE /api/rubrics/{id}` - Delete rubric

### 2. Upload Processor

**Purpose**: Handles file uploads and validates input formats.

**Key Classes**:
```python
class UploadProcessor:
    def validate_file(self, file: UploadFile) -> bool
    def save_file(self, file: UploadFile, student_id: str) -> str
    def extract_pages(self, file_path: str) -> List[Image]

class AnswerSheet:
    id: str
    student_id: str
    file_path: str
    upload_time: datetime
    status: ProcessingStatus
```

**API Endpoints**:
- `POST /api/upload` - Upload answer sheet
- `GET /api/uploads/{id}/status` - Check processing status

### 3. OCR Engine

**Purpose**: Converts handwritten text to digital format using preprocessing and OCR.

**Key Classes**:
```python
class OCREngine:
    def preprocess_image(self, image: Image) -> Image
    def extract_text(self, image: Image) -> str
    def get_confidence_score(self) -> float

class OCRResult:
    text: str
    confidence: float
    bounding_boxes: List[BoundingBox]
    processing_time: float
```

**Processing Pipeline**:
1. **Preprocessing** (OpenCV):
   - Noise reduction using Gaussian blur
   - Contrast enhancement using CLAHE
   - Skew correction using Hough transform
   - Binarization using adaptive thresholding

2. **Text Extraction**:
   - Primary: TrOCR for handwritten text
   - Fallback: Tesseract with handwriting configuration
   - Confidence scoring for quality assessment

### 4. Answer Segmenter

**Purpose**: Detects question numbers and segments answers accordingly.

**Key Classes**:
```python
class AnswerSegmenter:
    def detect_question_numbers(self, text: str) -> List[int]
    def segment_answers(self, text: str) -> Dict[int, str]
    def handle_duplicates(self, segments: Dict[int, str]) -> Dict[int, str]

class SegmentedAnswer:
    question_number: int
    answer_text: str
    confidence: float
    start_position: int
    end_position: int
```

**Segmentation Algorithm**:
1. Use regex patterns to detect question numbers (Q1, 1., (1), etc.)
2. Split text based on detected boundaries
3. Handle edge cases (missing numbers, duplicates, unordered)
4. Validate segmentation quality

### 5. Evaluation Engine

**Purpose**: Compares student answers with rubric criteria using semantic similarity.

**Key Classes**:
```python
class EvaluationEngine:
    def __init__(self):
        self.sentence_bert = SentenceTransformer('all-MiniLM-L6-v2')
    
    def evaluate_answer(self, answer: str, question: Question) -> EvaluationResult
    def calculate_similarity(self, text1: str, text2: str) -> float
    def award_partial_marks(self, similarity: float, max_marks: int) -> int

class EvaluationResult:
    question_number: int
    total_marks: int
    max_marks: int
    key_point_scores: List[KeyPointScore]
    explanation: str

class KeyPointScore:
    key_point: KeyPoint
    similarity_score: float
    marks_awarded: int
    matched_text: str
```

**Evaluation Algorithm**:
1. **Preprocessing**: Clean and normalize student answer text
2. **Embedding Generation**: Create sentence embeddings using Sentence-BERT
3. **Similarity Calculation**: Compute cosine similarity between answer and key points
4. **Threshold-based Marking**:
   - Similarity ≥ 0.8: Full marks
   - Similarity 0.6-0.8: Partial marks (proportional)
   - Similarity < 0.6: Zero marks
5. **Aggregation**: Sum marks across all key points for the question

### 6. Explanation Generator

**Purpose**: Creates detailed explanations for evaluation decisions.

**Key Classes**:
```python
class ExplanationGenerator:
    def generate_explanation(self, result: EvaluationResult) -> str
    def highlight_matched_text(self, answer: str, key_points: List[str]) -> str
    def create_feedback(self, missing_points: List[KeyPoint]) -> str

class Explanation:
    marks_breakdown: Dict[str, int]
    matched_concepts: List[str]
    missing_concepts: List[str]
    improvement_suggestions: List[str]
```

### 7. Results Dashboard

**Purpose**: Displays evaluation results with manual override capabilities.

**Key Classes**:
```python
class ResultsDashboard:
    def display_results(self, evaluation: Evaluation) -> ResultsView
    def allow_manual_override(self, question_id: str, new_marks: int)
    def export_results(self, format: str) -> str

class ResultsView:
    student_id: str
    total_score: int
    max_possible_score: int
    question_results: List[QuestionResult]
    overall_feedback: str
```

## Data Models

### Database Schema

```sql
-- Rubrics table
CREATE TABLE rubrics (
    id UUID PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Questions table
CREATE TABLE questions (
    id UUID PRIMARY KEY,
    rubric_id UUID REFERENCES rubrics(id),
    question_number INTEGER NOT NULL,
    question_text TEXT NOT NULL,
    max_marks INTEGER NOT NULL,
    model_answer TEXT
);

-- Key points table
CREATE TABLE key_points (
    id UUID PRIMARY KEY,
    question_id UUID REFERENCES questions(id),
    description TEXT NOT NULL,
    marks INTEGER NOT NULL,
    keywords TEXT[]
);

-- Answer sheets table
CREATE TABLE answer_sheets (
    id UUID PRIMARY KEY,
    student_id VARCHAR(100) NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    upload_time TIMESTAMP DEFAULT NOW(),
    status VARCHAR(50) DEFAULT 'uploaded'
);

-- Evaluations table
CREATE TABLE evaluations (
    id UUID PRIMARY KEY,
    answer_sheet_id UUID REFERENCES answer_sheets(id),
    rubric_id UUID REFERENCES rubrics(id),
    total_marks INTEGER,
    max_marks INTEGER,
    evaluation_time TIMESTAMP DEFAULT NOW()
);

-- Question evaluations table
CREATE TABLE question_evaluations (
    id UUID PRIMARY KEY,
    evaluation_id UUID REFERENCES evaluations(id),
    question_id UUID REFERENCES questions(id),
    student_answer TEXT,
    marks_awarded INTEGER,
    ai_marks INTEGER,
    manual_override BOOLEAN DEFAULT FALSE,
    explanation TEXT
);
```

### File Storage Structure

```
uploads/
├── answer_sheets/
│   ├── {student_id}/
│   │   ├── {timestamp}_{filename}
│   │   └── processed/
│   │       ├── ocr_result.json
│   │       └── segmented_answers.json
└── temp/
    └── processing/
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

Now I need to analyze the acceptance criteria to determine which ones can be tested as properties:

Based on the prework analysis, I'll now convert the testable acceptance criteria into correctness properties:

### Property 1: Rubric Data Completeness
*For any* rubric creation request with valid data (question text, maximum marks, key points, marks per key point, model answers), the system should successfully store all provided fields and make them retrievable with a unique identifier.
**Validates: Requirements 1.2, 1.3, 8.1**

### Property 2: Rubric Validation Enforcement  
*For any* rubric where the sum of key point marks exceeds the maximum marks for a question, the system should reject the rubric and return a validation error.
**Validates: Requirements 1.5**

### Property 3: Rubric Retrieval Completeness
*For any* set of previously created rubrics, retrieving all rubrics should return exactly the same rubrics that were successfully stored.
**Validates: Requirements 1.4**

### Property 4: File Type Validation
*For any* file upload, the system should accept files with extensions PNG, JPG, or PDF, and reject all other file types with appropriate error messages.
**Validates: Requirements 2.1**

### Property 5: Student Association Persistence
*For any* uploaded answer sheet with a provided student ID, the system should maintain the association between the file and student ID throughout all processing stages.
**Validates: Requirements 2.2**

### Property 6: OCR Pipeline Execution
*For any* valid image input, the OCR engine should successfully preprocess the image using OpenCV and extract text using TrOCR or Tesseract, producing a non-empty result or appropriate error message.
**Validates: Requirements 2.3, 2.4**

### Property 7: OCR Error Handling
*For any* OCR processing failure, the system should generate clear error messages and maintain the ability to accept re-upload attempts.
**Validates: Requirements 2.5**

### Property 8: Question Number Detection
*For any* text containing question numbers in standard formats (Q1, 1., (1), etc.), the answer segmentation should correctly identify all question numbers present.
**Validates: Requirements 3.1**

### Property 9: Answer Segmentation Correctness
*For any* text with detected question numbers, the segmentation should split the text such that each segment contains only content belonging to its respective question number.
**Validates: Requirements 3.2**

### Property 10: Unordered Answer Handling
*For any* text where answers appear in non-sequential question order, the segmentation should still correctly associate each answer with its proper question number.
**Validates: Requirements 3.3**

### Property 11: Duplicate Answer Filtering
*For any* text containing multiple answers for the same question number, the system should process only the first occurrence and ignore subsequent duplicates.
**Validates: Requirements 3.4**

### Property 12: Segmentation Fallback Detection
*For any* text where question numbers cannot be reliably detected, the system should identify this condition and flag it for manual intervention.
**Validates: Requirements 3.5**

### Property 13: Evaluation Coverage Completeness
*For any* segmented student answer and corresponding rubric question, the evaluation engine should compare the answer against all key points defined in the rubric.
**Validates: Requirements 4.1**

### Property 14: Semantic Similarity Calculation
*For any* answer-keypoint comparison, the evaluation engine should use Sentence-BERT to calculate semantic similarity and produce a score between 0 and 1.
**Validates: Requirements 4.2**

### Property 15: Proportional Marking Logic
*For any* semantic similarity score and maximum marks, the system should award marks proportionally: full marks for similarity ≥ 0.8, proportional marks for 0.6-0.8, and zero marks for < 0.6.
**Validates: Requirements 4.3, 4.4, 4.5**

### Property 16: Explanation Generation Completeness
*For any* completed evaluation, the system should generate explanations that include marks awarded per key point, similarity scores used for decisions, and identification of missing or partially matched points.
**Validates: Requirements 5.1, 5.2, 5.3**

### Property 17: Answer Matching Identification
*For any* student answer and key points, the explanation should correctly identify and highlight the specific text portions that matched each key point.
**Validates: Requirements 5.4**

### Property 18: Results Calculation Accuracy
*For any* completed evaluation, the total score should equal the sum of all individual question marks, and per-question marks should equal the sum of all key point marks for that question.
**Validates: Requirements 6.1, 6.2**

### Property 19: Comprehensive Feedback Generation
*For any* evaluated answer sheet, the system should generate detailed explanations for every question that was evaluated.
**Validates: Requirements 6.3**

### Property 20: Manual Override Persistence
*For any* manual mark override, the system should store both the original AI-calculated marks and the teacher-adjusted marks, maintaining both values permanently.
**Validates: Requirements 6.4, 6.5**

### Property 21: Processing Data Persistence
*For any* answer sheet that undergoes OCR processing and evaluation, all intermediate results (OCR text, segmented answers, evaluation scores) and final results should be persistently stored and retrievable.
**Validates: Requirements 8.2, 8.3**

### Property 22: System Restart Data Integrity
*For any* data stored before a system restart, all rubrics, answer sheets, and evaluation results should remain accessible and unchanged after the system restarts.
**Validates: Requirements 8.4**

### Property 23: Data Consistency Validation
*For any* stored data, the system should maintain referential integrity between related entities (rubrics-questions-keypoints, answer sheets-evaluations-results) and prevent data corruption.
**Validates: Requirements 8.5**

## Error Handling

### OCR Processing Errors
- **Image Quality Issues**: Implement confidence scoring and retry mechanisms
- **Unsupported Formats**: Clear error messages with supported format list
- **Processing Timeouts**: Configurable timeout limits with progress indicators

### Segmentation Errors
- **Missing Question Numbers**: Manual segmentation interface
- **Ambiguous Boundaries**: Confidence scoring and manual review options
- **Malformed Text**: Preprocessing and cleaning algorithms

### Evaluation Errors
- **Model Loading Failures**: Graceful degradation and error reporting
- **Similarity Calculation Errors**: Fallback algorithms and error logging
- **Threshold Configuration**: Configurable similarity thresholds per rubric

### Data Persistence Errors
- **Database Connection Issues**: Connection pooling and retry logic
- **File Storage Failures**: Multiple storage backends and backup mechanisms
- **Data Validation Errors**: Comprehensive input validation and sanitization

## Testing Strategy

The system will employ a dual testing approach combining unit tests for specific functionality and property-based tests for universal correctness properties.

### Unit Testing Approach
Unit tests will focus on:
- **Specific Examples**: Test known input-output pairs for each component
- **Edge Cases**: Empty inputs, malformed data, boundary conditions
- **Integration Points**: API endpoints, database operations, file handling
- **Error Conditions**: Invalid inputs, system failures, timeout scenarios

### Property-Based Testing Configuration
Property-based tests will be implemented using **Hypothesis** for Python, with the following configuration:
- **Minimum 100 iterations** per property test to ensure comprehensive input coverage
- **Custom generators** for domain-specific data (rubrics, answer sheets, OCR text)
- **Shrinking strategies** to find minimal failing examples
- **Stateful testing** for complex workflows involving multiple operations

Each property test will be tagged with a comment referencing its design document property:
```python
# Feature: ai-answer-evaluation, Property 1: Rubric Data Completeness
def test_rubric_data_completeness(rubric_data):
    # Test implementation
```

### Testing Framework Integration
- **pytest** for unit test execution and fixtures
- **Hypothesis** for property-based test generation
- **pytest-asyncio** for testing FastAPI async endpoints
- **pytest-mock** for controlled mocking of external dependencies
- **Coverage.py** for test coverage analysis

### Test Data Management
- **Synthetic Data Generation**: Create realistic test rubrics and answer sheets
- **OCR Test Corpus**: Curated set of handwritten samples with known ground truth
- **Performance Benchmarks**: Standardized test cases for performance regression testing
- **Security Test Cases**: Input validation and injection attack prevention

The testing strategy ensures that both specific functionality works correctly (unit tests) and that universal properties hold across all possible inputs (property-based tests), providing comprehensive validation of system correctness.