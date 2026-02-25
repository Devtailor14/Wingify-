"""
database.py - SQLAlchemy database models and session management.

Provides a SQLite database for persisting analysis results,
including job status tracking and error logging.
"""

import os
import logging
from contextlib import contextmanager
from datetime import datetime

from sqlalchemy import create_engine, Column, String, Text, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Database Configuration
# ---------------------------------------------------------------------------
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./financial_analyzer.db")

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},  # Required for SQLite
    pool_pre_ping=True,  # Verify connections before use
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------
class AnalysisResult(Base):
    """Stores the result of a financial document analysis job.

    Attributes:
        id: Unique job identifier (UUID).
        filename: Original name of the uploaded PDF file.
        query: The user's analysis query.
        status: Current job status - one of: pending, processing, completed, failed.
        analysis: The AI-generated analysis text (populated on completion).
        error: Error message if the job failed.
        created_at: Timestamp when the job was created.
        completed_at: Timestamp when the job finished (success or failure).
    """

    __tablename__ = "analysis_results"

    id = Column(String, primary_key=True, index=True)
    filename = Column(String, nullable=False)
    query = Column(Text, nullable=False)
    status = Column(String, default="pending")
    analysis = Column(Text, nullable=True)
    error = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    def __repr__(self):
        return f"<AnalysisResult(id={self.id}, status={self.status}, file={self.filename})>"


# ---------------------------------------------------------------------------
# Database Utilities
# ---------------------------------------------------------------------------
def init_db():
    """Create all database tables if they don't exist."""
    Base.metadata.create_all(bind=engine)
    logger.info("Database initialized successfully")


@contextmanager
def get_db_session():
    """Context manager for database sessions with automatic cleanup.

    Usage:
        with get_db_session() as db:
            db.query(AnalysisResult).all()
    """
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_db():
    """FastAPI dependency for database sessions."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
