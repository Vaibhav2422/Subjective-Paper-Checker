# AI-Assisted Subjective Answer Paper Evaluation System

## Project Structure

This project implements a FastAPI-based system for evaluating handwritten subjective answers using AI. The project follows a modular architecture with clear separation of concerns.

### Directory Structure

```
app/
├── __init__.py
├── main.py                 # FastAPI application entry point
├── core/
│   ├── config.py          # Application configuration
│   ├── database.py        # Database connection and session management
│   └── init_db.py         # Database initialization script
├── models/
│   ├── base.py            # Base model with common fields
│   ├── rubric.py          # Rubric, Question, and KeyPoint models
│   ├── answer_sheet.py    # Answer sheet model
│   └── evaluation.py      # Evaluation models
├── schemas/
│   ├── rubric.py          # Pydantic schemas for rubrics
│   └── answer_sheet.py    # Pydantic schemas for answer sheets
├── api/
│   └── v1/
│       ├── api.py         # API router
│       └── endpoints/
│           ├── rubrics.py      # Rubric endpoints
│           ├── answer_sheets.py # Answer sheet endpoints
│           └── evaluations.py  # Evaluation endpoints
└── services/
    ├── rubric_service.py       # Rubric business logic
    └── answer_sheet_service.py # Answer sheet business logic

tests/
├── conftest.py            # Test configuration and fixtures
└── test_property_system_restart_data_integrity.py  # Property-based tests

static/
└── style.css              # Basic CSS styling

requirements.txt           # Python dependencies
run.py                     # Application startup script
.env.example              # Environment variables example
```

## Core Dependencies

- **FastAPI**: Modern web framework for building APIs
- **SQLAlchemy**: SQL toolkit and ORM
- **Pydantic**: Data validation using Python type annotations
- **Uvicorn**: ASGI server for running FastAPI
- **Hypothesis**: Property-based testing framework
- **Pytest**: Testing framework

## Database Models

### Rubric System
- **Rubric**: Container for evaluation criteria
- **Question**: Individual questions within a rubric
- **KeyPoint**: Specific evaluation points with marks allocation

### Answer Processing
- **AnswerSheet**: Uploaded answer sheet files
- **Evaluation**: Evaluation results linking answer sheets to rubrics
- **QuestionEvaluation**: Individual question evaluation results

## Configuration

The system uses environment variables for configuration. Copy `.env.example` to `.env` and adjust settings:

```bash
DATABASE_URL=sqlite:///./evaluation_system.db
UPLOAD_DIR=uploads
MAX_FILE_SIZE=10485760
```

## Running the Application

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Initialize the database and start the server:
```bash
python run.py
```

3. Access the API documentation at: http://localhost:8000/docs

## Testing

The project includes property-based tests for data integrity:

```bash
# Run all tests
python -m pytest

# Run specific property tests
python -m pytest tests/test_property_system_restart_data_integrity.py -v
```

## Property-Based Testing

The system includes Property 22: System Restart Data Integrity tests that verify:
- Rubric data persists after system restart
- Answer sheet data persists after system restart  
- Database connections work correctly after restart

These tests use Hypothesis to generate random test data and verify that all stored data remains accessible and unchanged after simulated system restarts.

## API Endpoints

### Rubrics
- `POST /api/v1/rubrics` - Create a new rubric
- `GET /api/v1/rubrics` - List all rubrics
- `GET /api/v1/rubrics/{id}` - Get specific rubric
- `PUT /api/v1/rubrics/{id}` - Update rubric
- `DELETE /api/v1/rubrics/{id}` - Delete rubric

### Answer Sheets
- `POST /api/v1/answer-sheets/upload` - Upload answer sheet
- `GET /api/v1/answer-sheets` - List answer sheets
- `GET /api/v1/answer-sheets/{id}` - Get specific answer sheet
- `DELETE /api/v1/answer-sheets/{id}` - Delete answer sheet

### Evaluations
- `GET /api/v1/evaluations` - List evaluations (placeholder)
- `GET /api/v1/evaluations/{id}` - Get evaluation (placeholder)

## Next Steps

This completes Task 1 of the implementation plan. The next tasks will implement:
- Rubric management system (Task 2)
- File upload and processing (Task 4)
- OCR engine with preprocessing (Task 5)
- Answer segmentation system (Task 6)
- Semantic evaluation engine (Task 8)
- And more...