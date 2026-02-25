"""
main.py - FastAPI application for the Financial Document Analyzer.

Provides REST API endpoints for:
- Synchronous financial document analysis (/analyze)
- Asynchronous analysis via Celery queue (/analyze/async)
- Job status tracking (/status/{job_id})
- Analysis history (/results)
"""

import os
import uuid
import logging
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from crewai import Crew, Process

from agents import financial_analyst, verifier, investment_advisor, risk_assessor
from task import (
    analyze_financial_document, investment_analysis,
    risk_assessment, verification,
)
from database import init_db, get_db_session, AnalysisResult

# ---------------------------------------------------------------------------
# Logging Configuration
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
MAX_FILE_SIZE_MB = 50
ALLOWED_EXTENSIONS = {".pdf"}
DEFAULT_QUERY = "Analyze this financial document for investment insights"

# ---------------------------------------------------------------------------
# Application Setup
# ---------------------------------------------------------------------------
app = FastAPI(
    title="Financial Document Analyzer",
    description=(
        "AI-powered financial document analysis system using CrewAI agents. "
        "Upload financial PDFs and receive comprehensive analysis including "
        "investment recommendations and risk assessments."
    ),
    version="1.0.0",
)


@app.on_event("startup")
def on_startup():
    """Initialize the database tables when the server starts."""
    init_db()
    logger.info("Financial Document Analyzer API started")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _validate_upload(file: UploadFile, content: bytes) -> None:
    """Validate the uploaded file is a proper PDF within size limits.

    Args:
        file: The uploaded file object.
        content: Raw file bytes.

    Raises:
        HTTPException: If validation fails (wrong type or too large).
    """
    # Check file extension
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Only PDF files are accepted. Got: '{ext}' extension.",
        )

    # Check file size
    size_mb = len(content) / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        raise HTTPException(
            status_code=400,
            detail=f"File too large ({size_mb:.1f} MB). Maximum is {MAX_FILE_SIZE_MB} MB.",
        )


def _sanitize_query(query: Optional[str]) -> str:
    """Return a clean, non-empty query string."""
    if not query or not query.strip():
        return DEFAULT_QUERY
    return query.strip()


def run_crew(query: str, file_path: str) -> str:
    """Execute the full CrewAI analysis pipeline.

    Runs four agents sequentially:
    1. Verifier - confirms document validity
    2. Financial Analyst - extracts metrics and trends
    3. Investment Advisor - provides recommendations
    4. Risk Assessor - evaluates financial risks

    Args:
        query: The user's analysis question.
        file_path: Path to the uploaded PDF.

    Returns:
        The combined analysis result as a string.
    """
    logger.info(f"Starting CrewAI pipeline for: {query[:80]}...")

    financial_crew = Crew(
        agents=[verifier, financial_analyst, investment_advisor, risk_assessor],
        tasks=[verification, analyze_financial_document, investment_analysis, risk_assessment],
        process=Process.sequential,
    )

    result = financial_crew.kickoff({"query": query, "file_path": file_path})
    logger.info("CrewAI pipeline completed successfully")
    return result


# ---------------------------------------------------------------------------
# API Endpoints
# ---------------------------------------------------------------------------
@app.get("/")
async def health_check():
    """Health check endpoint to verify the API is running."""
    return {"message": "Financial Document Analyzer API is running"}


@app.post("/analyze")
async def analyze_document_endpoint(
    file: UploadFile = File(..., description="PDF financial document to analyze"),
    query: str = Form(default=DEFAULT_QUERY, description="Specific analysis question"),
):
    """Upload and analyze a financial document synchronously.

    The document goes through a 4-agent analysis pipeline and the
    full results are returned in the response. Results are also
    saved to the database for future retrieval.
    """
    file_id = str(uuid.uuid4())
    file_path = f"data/financial_document_{file_id}.pdf"

    try:
        # Read and validate the uploaded file
        content = await file.read()
        _validate_upload(file, content)

        query = _sanitize_query(query)

        # Save the file to disk for processing
        os.makedirs("data", exist_ok=True)
        with open(file_path, "wb") as f:
            f.write(content)

        logger.info(f"Processing file: {file.filename} ({len(content)} bytes)")

        # Run the analysis pipeline
        response = run_crew(query=query, file_path=file_path)

        # Persist the result to the database
        with get_db_session() as db:
            db.add(AnalysisResult(
                id=file_id,
                filename=file.filename,
                query=query,
                status="completed",
                analysis=str(response),
                completed_at=datetime.utcnow(),
            ))

        return {
            "status": "success",
            "job_id": file_id,
            "query": query,
            "analysis": str(response),
            "file_processed": file.filename,
        }

    except HTTPException:
        raise  # Re-raise validation errors as-is

    except Exception as e:
        logger.error(f"Analysis failed for {file.filename}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error processing financial document: {str(e)}",
        )

    finally:
        # Always clean up the temporary file
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except OSError:
                logger.warning(f"Failed to clean up temp file: {file_path}")


@app.post("/analyze/async")
async def analyze_document_async(
    file: UploadFile = File(..., description="PDF financial document to analyze"),
    query: str = Form(default=DEFAULT_QUERY, description="Specific analysis question"),
):
    """Submit a financial document for asynchronous background analysis.

    The document is saved and a Celery task is queued for processing.
    Use the returned job_id with GET /status/{job_id} to check progress.

    Requires Redis and a running Celery worker.
    """
    file_id = str(uuid.uuid4())
    file_path = f"data/financial_document_{file_id}.pdf"

    try:
        content = await file.read()
        _validate_upload(file, content)

        query = _sanitize_query(query)

        os.makedirs("data", exist_ok=True)
        with open(file_path, "wb") as f:
            f.write(content)

        # Create a pending job record in the database
        with get_db_session() as db:
            db.add(AnalysisResult(
                id=file_id,
                filename=file.filename,
                query=query,
                status="pending",
            ))

        # Queue the analysis task
        from worker import analyze_document_task
        analyze_document_task.delay(job_id=file_id, query=query, file_path=file_path)

        logger.info(f"Queued async analysis job {file_id} for {file.filename}")

        return {
            "status": "queued",
            "job_id": file_id,
            "message": "Document submitted for analysis. Use GET /status/{job_id} to check progress.",
        }

    except HTTPException:
        raise

    except Exception as e:
        logger.error(f"Failed to queue analysis for {file.filename}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error queuing document for analysis: {str(e)}",
        )


@app.get("/status/{job_id}")
async def get_job_status(job_id: str):
    """Check the status of an analysis job by its ID.

    Returns job metadata and, if completed, the full analysis results.
    """
    with get_db_session() as db:
        job = db.query(AnalysisResult).filter(AnalysisResult.id == job_id).first()
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")

        response = {
            "job_id": job.id,
            "filename": job.filename,
            "query": job.query,
            "status": job.status,
            "created_at": str(job.created_at),
        }

        if job.status == "completed":
            response["analysis"] = job.analysis
            response["completed_at"] = str(job.completed_at)
        elif job.status == "failed":
            response["error"] = job.error
            response["completed_at"] = str(job.completed_at)

        return response


@app.get("/results")
async def list_results():
    """List all analysis results stored in the database.

    Returns a summary of each job (without the full analysis text).
    Use GET /status/{job_id} to retrieve the full analysis.
    """
    with get_db_session() as db:
        jobs = db.query(AnalysisResult).order_by(
            AnalysisResult.created_at.desc()
        ).all()

        return {
            "total": len(jobs),
            "results": [
                {
                    "job_id": job.id,
                    "filename": job.filename,
                    "query": job.query,
                    "status": job.status,
                    "created_at": str(job.created_at),
                    "completed_at": str(job.completed_at) if job.completed_at else None,
                }
                for job in jobs
            ],
        }


# ---------------------------------------------------------------------------
# Entry Point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)