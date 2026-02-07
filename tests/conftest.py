"""
Test configuration and fixtures
"""
import pytest
import tempfile
import os
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from app.main import app
from app.core.database import get_db, Base
from app.core.config import settings


@pytest.fixture(scope="session")
def temp_db():
    """Create a temporary database for testing"""
    # Create temporary database file
    db_fd, db_path = tempfile.mkstemp(suffix='.db')
    os.close(db_fd)
    
    # Create engine and session
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    # Create tables
    Base.metadata.create_all(bind=engine)
    
    # Set the session factory for testing
    from app.core.database import set_session_factory
    set_session_factory(TestingSessionLocal)
    
    yield engine, TestingSessionLocal, db_path
    
    # Reset session factory
    set_session_factory(None)
    
    # Dispose of the engine to close all connections
    engine.dispose()
    
    # Cleanup - try to remove the file, ignore errors on Windows
    try:
        os.unlink(db_path)
    except PermissionError:
        # On Windows, the file might still be locked
        pass


@pytest.fixture
def db_session(temp_db):
    """Create a database session for testing"""
    engine, TestingSessionLocal, db_path = temp_db
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(temp_db):
    """Create a test client with temporary database"""
    engine, TestingSessionLocal, db_path = temp_db
    
    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()
    
    app.dependency_overrides[get_db] = override_get_db
    
    with TestClient(app) as test_client:
        yield test_client
    
    app.dependency_overrides.clear()


@pytest.fixture
def temp_upload_dir():
    """Create a temporary upload directory"""
    with tempfile.TemporaryDirectory() as temp_dir:
        # Override the upload directory setting
        original_upload_dir = settings.UPLOAD_DIR
        settings.UPLOAD_DIR = temp_dir
        yield temp_dir
        settings.UPLOAD_DIR = original_upload_dir