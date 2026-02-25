"""
tools.py - Custom CrewAI tools for financial document processing.

This module provides tools for reading PDF financial documents,
analyzing investment data, and assessing financial risk.
"""

import os
import logging
from dotenv import load_dotenv

load_dotenv()

from crewai_tools import SerperDevTool
from crewai.tools import tool
from langchain_community.document_loaders import PyPDFLoader

# Configure module logger
logger = logging.getLogger(__name__)

# Web search tool for fetching real-time market data
search_tool = SerperDevTool()


@tool("Read Financial Document")
def read_financial_document_tool(file_path: str = "data/sample.pdf") -> str:
    """Read and extract text content from a PDF financial document.

    Args:
        file_path: Path to the PDF file to read. Defaults to 'data/sample.pdf'.

    Returns:
        Extracted text content from all pages of the PDF document.

    Raises:
        FileNotFoundError: If the specified PDF file does not exist.
        ValueError: If the file is not a valid PDF document.
    """
    if not os.path.exists(file_path):
        logger.error(f"File not found: {file_path}")
        raise FileNotFoundError(f"Financial document not found at: {file_path}")

    if not file_path.lower().endswith(".pdf"):
        raise ValueError(f"Expected a PDF file, got: {file_path}")

    logger.info(f"Reading financial document from: {file_path}")
    pages = PyPDFLoader(file_path=file_path).load()

    # Build the full report by cleaning each page
    cleaned_pages = []
    for page in pages:
        content = page.page_content

        # Collapse multiple blank lines into single newlines
        while "\n\n" in content:
            content = content.replace("\n\n", "\n")

        cleaned_pages.append(content)

    full_report = "\n".join(cleaned_pages)
    logger.info(f"Successfully extracted {len(pages)} pages ({len(full_report)} chars)")
    return full_report


@tool("Analyze Investment Data")
def analyze_investment_tool(financial_document_data: str) -> str:
    """Clean and process raw financial document text for investment analysis.

    Removes extra whitespace and normalizes formatting to prepare
    the document data for downstream analysis by other agents.

    Args:
        financial_document_data: Raw text extracted from a financial document.

    Returns:
        Cleaned and normalized financial document text.
    """
    import re

    # Normalize whitespace: collapse multiple spaces into one
    cleaned = re.sub(r" {2,}", " ", financial_document_data)

    # Normalize line endings
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)

    logger.info(f"Cleaned document: {len(financial_document_data)} -> {len(cleaned)} chars")
    return cleaned


@tool("Assess Financial Risk")
def risk_assessment_tool(financial_document_data: str) -> str:
    """Perform a preliminary keyword-based risk assessment on financial data.

    Scans the document for common risk-related terms and provides
    an initial risk level categorization to guide deeper analysis.

    Args:
        financial_document_data: Text content of the financial document.

    Returns:
        A summary string with the assessed risk level and indicator count.
    """
    risk_keywords = [
        "debt", "loss", "decline", "risk", "liability",
        "deficit", "impairment", "restructuring", "default", "volatility"
    ]

    document_lower = financial_document_data.lower()
    matched_keywords = [kw for kw in risk_keywords if kw in document_lower]
    risk_count = len(matched_keywords)

    if risk_count >= 6:
        risk_level = "HIGH"
    elif risk_count >= 3:
        risk_level = "MODERATE"
    else:
        risk_level = "LOW"

    logger.info(f"Risk assessment complete: {risk_level} ({risk_count} indicators)")
    return (
        f"Preliminary Risk Level: {risk_level}\n"
        f"Risk indicators found ({risk_count}/{len(risk_keywords)}): "
        f"{', '.join(matched_keywords) if matched_keywords else 'None'}"
    )