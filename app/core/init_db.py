"""
Database initialization script
"""
from sqlalchemy.orm import Session

from app.core.database import SessionLocal, engine
from app.models.base import BaseModel
from app.models.rubric import Rubric, Question, KeyPoint
from app.models.answer_sheet import AnswerSheet
from app.models.evaluation import Evaluation, QuestionEvaluation


def init_db() -> None:
    """Initialize database tables"""
    # Import all models to ensure they are registered with SQLAlchemy
    from app.models import rubric, answer_sheet, evaluation
    
    # Create all tables
    BaseModel.metadata.create_all(bind=engine)


def create_sample_data() -> None:
    """Create sample data for testing (optional)"""
    db = SessionLocal()
    
    try:
        # Check if sample data already exists
        existing_rubric = db.query(Rubric).first()
        if existing_rubric:
            print("Sample data already exists")
            return
        
        # Create a sample rubric
        sample_rubric = Rubric(name="Sample Math Rubric")
        db.add(sample_rubric)
        db.flush()
        
        # Create a sample question
        sample_question = Question(
            rubric_id=sample_rubric.id,
            question_number=1,
            question_text="Solve the quadratic equation x² + 5x + 6 = 0",
            max_marks=10,
            model_answer="x² + 5x + 6 = 0\n(x + 2)(x + 3) = 0\nx = -2 or x = -3"
        )
        db.add(sample_question)
        db.flush()
        
        # Create sample key points
        key_points = [
            KeyPoint(
                question_id=sample_question.id,
                description="Correctly factorize the quadratic equation",
                marks=5,
                keywords=["factor", "factorize", "(x+2)", "(x+3)"]
            ),
            KeyPoint(
                question_id=sample_question.id,
                description="Find the correct roots/solutions",
                marks=3,
                keywords=["x = -2", "x = -3", "roots", "solutions"]
            ),
            KeyPoint(
                question_id=sample_question.id,
                description="Show proper working/steps",
                marks=2,
                keywords=["working", "steps", "method"]
            )
        ]
        
        for kp in key_points:
            db.add(kp)
        
        db.commit()
        print("Sample data created successfully")
        
    except Exception as e:
        print(f"Error creating sample data: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    print("Initializing database...")
    init_db()
    print("Database initialized successfully")
    
    print("Creating sample data...")
    create_sample_data()