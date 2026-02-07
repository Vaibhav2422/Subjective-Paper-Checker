# Web Interface Guide

## Overview

The AI Answer Evaluation System now includes a complete dark mode web interface for managing rubrics, uploading answer sheets, and viewing evaluation results.

## Features

### 1. Home Page (`/`)
- Overview of the system
- Quick navigation to main features
- System workflow explanation

### 2. Rubric Management (`/rubrics`)
- Create new rubrics with questions and key points
- View all existing rubrics
- Delete rubrics
- Dynamic form for adding multiple questions and key points

### 3. Upload Answer Sheets (`/upload`)
- Upload scanned answer sheets (PNG, JPG, PDF)
- Select rubric for evaluation
- Real-time processing status tracking
- View recent uploads

### 4. Results Dashboard (`/results`)
- View all evaluation results
- Filter by student ID
- Detailed result view with:
  - Per-question marks breakdown
  - Student answers
  - AI-generated explanations
  - Manual override capability

## Complete Workflow Integration

The system now integrates all components into a seamless workflow:

1. **Upload** → Answer sheet is uploaded and validated
2. **OCR Processing** → Text is extracted from the image
3. **Answer Segmentation** → Answers are split by question number
4. **Evaluation** → Semantic similarity analysis evaluates answers
5. **Results** → Detailed results with explanations are generated

### Background Processing

The workflow runs asynchronously in the background:
- Upload returns immediately with an answer sheet ID
- Processing status can be polled via the status endpoint
- Frontend automatically updates progress indicators
- Redirects to results page when complete

## API Endpoints

### Answer Sheets
- `POST /api/v1/answer-sheets/upload` - Upload and start processing
- `GET /api/v1/answer-sheets/{id}/status` - Get processing status
- `GET /api/v1/answer-sheets` - List all answer sheets

### Rubrics
- `POST /api/v1/rubrics` - Create rubric
- `GET /api/v1/rubrics` - List all rubrics
- `GET /api/v1/rubrics/{id}` - Get specific rubric
- `DELETE /api/v1/rubrics/{id}` - Delete rubric

### Results
- `GET /api/v1/results` - List all evaluations
- `GET /api/v1/results/{id}` - Get detailed evaluation results
- `PUT /api/v1/results/{id}/override` - Apply manual mark override

## Running the Application

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run the server:
```bash
python run.py
```

3. Access the web interface:
```
http://localhost:8000
```

## Dark Mode Design

The interface features a modern dark mode design with:
- Dark background (#1a1a1a)
- High contrast text for readability
- Blue accent color (#4a9eff)
- Smooth transitions and hover effects
- Responsive layout for mobile devices

## Error Handling

The system includes comprehensive error handling:
- File validation errors
- OCR processing failures
- Segmentation issues
- Evaluation errors
- Clear error messages displayed to users
- Retry mechanisms for failed operations

## Manual Overrides

Teachers can manually adjust marks:
1. View evaluation results
2. Click on a result to see details
3. Enter new marks for any question
4. System saves both AI marks and manual overrides
5. Total score is automatically recalculated

## Data Persistence

All data is persisted in the database:
- Rubrics and questions
- Answer sheets and processing status
- OCR text and segmented answers
- Evaluation results and explanations
- Manual overrides

## Future Enhancements

Potential improvements:
- CSV export for results
- Batch upload processing
- Advanced filtering and search
- Analytics dashboard
- User authentication
- Role-based access control
