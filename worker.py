"""
worker.py - Celery worker for asynchronous financial document analysis.

Processes analysis jobs in the background using a Redis-backed task queue.
This enables the API to handle concurrent requests without blocking.

Usage:
    celery -A worker.celery_app worker --loglevel=info
"""

import os
import logging
from datetime import datetime

from dotenv import load_dotenv
load_dotenv()

from celery import Celery
from database import get_db_session, AnalysisResult

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Celery Configuration
# ---------------------------------------------------------------------------
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    "financial_analyzer",
    broker=REDIS_URL,
    backend=REDIS_URL,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,           # Re-queue tasks if the worker crashes
    worker_prefetch_multiplier=1,  # Process one task at a time per worker
)


# ---------------------------------------------------------------------------
# Background Tasks
# ---------------------------------------------------------------------------
@celery_app.task(bind=True, name="analyze_document_task", max_retries=2)
def analyze_document_task(self, job_id: str, query: str, file_path: str):
    """Process a financial document analysis job in the background.

    This task is queued by the /analyze/async endpoint and runs the full
    CrewAI pipeline (verification → analysis → investment → risk).

    Args:
        job_id: Unique identifier for this analysis job.
        query: The user's analysis query.
        file_path: Path to the uploaded PDF file.

    Returns:
        Dict with status and analysis text on success.

    Raises:
        Exception: Re-raised after saving error details to the database.
    """
    logger.info(f"Starting analysis job {job_id} for query: {query[:50]}...")

    try:
        # Mark job as processing
        with get_db_session() as db:
            job = db.query(AnalysisResult).filter(AnalysisResult.id == job_id).first()
            if job:
                job.status = "processing"

        # Import here to avoid circular imports at module level
        from crewai import Crew, Process
        from agents import financial_analyst, verifier, investment_advisor, risk_assessor
        from task import (
            analyze_financial_document, investment_analysis,
            risk_assessment, verification,
        )

        # Run the full analysis pipeline
        financial_crew = Crew(
            agents=[verifier, financial_analyst, investment_advisor, risk_assessor],
            tasks=[verification, analyze_financial_document, investment_analysis, risk_assessment],
            process=Process.sequential,
        )

        result = financial_crew.kickoff({"query": query, "file_path": file_path})

        # Save successful result
        with get_db_session() as db:
            job = db.query(AnalysisResult).filter(AnalysisResult.id == job_id).first()
            if job:
                job.status = "completed"
                job.analysis = str(result)
                job.completed_at = datetime.utcnow()

        logger.info(f"Job {job_id} completed successfully")
        return {"status": "completed", "analysis": str(result)}

    except Exception as exc:
        # Save error details to database
        logger.error(f"Job {job_id} failed: {exc}")
        with get_db_session() as db:
            job = db.query(AnalysisResult).filter(AnalysisResult.id == job_id).first()
            if job:
                job.status = "failed"
                job.error = str(exc)
                job.completed_at = datetime.utcnow()
        raise

    finally:
        # Clean up the uploaded file
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
                logger.info(f"Cleaned up temporary file: {file_path}")
            except OSError as e:
                logger.warning(f"Failed to clean up {file_path}: {e}")
