"""
Database configuration and session management
"""
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from typing import Generator, Optional, Callable

from app.core.config import settings

# Create SQLAlchemy engine
engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {}
)

# Create SessionLocal class
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create Base class for models
Base = declarative_base()

# Global variable to hold the session factory (can be overridden for testing)
_session_factory: Optional[Callable[[], Session]] = None


def set_session_factory(factory: Callable[[], Session]) -> None:
    """
    Set a custom session factory (primarily for testing)
    
    Args:
        factory: A callable that returns a Session instance
    """
    global _session_factory
    _session_factory = factory


def get_session_factory() -> Callable[[], Session]:
    """
    Get the current session factory
    
    Returns:
        The session factory callable
    """
    return _session_factory if _session_factory is not None else SessionLocal


def get_db() -> Generator[Session, None, None]:
    """
    Dependency to get database session
    """
    factory = get_session_factory()
    db = factory()
    try:
        yield db
    finally:
        db.close()