"""
agents.py - CrewAI agent definitions for financial document analysis.

Defines four specialized agents that work together in a sequential pipeline:
1. Document Verifier - validates document authenticity
2. Financial Analyst - extracts and analyzes financial data
3. Investment Advisor - provides investment recommendations
4. Risk Assessor - evaluates financial risks
"""

import os
import logging
from dotenv import load_dotenv

load_dotenv()

from crewai import Agent, LLM
from tools import search_tool, read_financial_document_tool

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# LLM Configuration
# ---------------------------------------------------------------------------
# Using Google Gemini as the language model for all agents.
# The API key is loaded from the GEMINI_API_KEY environment variable.
# ---------------------------------------------------------------------------
llm = LLM(
    model="gemini/gemini-2.0-flash",
    api_key=os.getenv("GEMINI_API_KEY"),
)

# ---------------------------------------------------------------------------
# Agent Definitions
# ---------------------------------------------------------------------------

financial_analyst = Agent(
    role="Senior Financial Analyst",
    goal=(
        "Provide accurate, data-driven financial analysis based on the "
        "user's query: {query}. Extract key metrics, identify trends, "
        "and deliver insights grounded in the actual document data."
    ),
    verbose=True,
    memory=True,
    backstory=(
        "You are a seasoned financial analyst with over 15 years of experience "
        "in equity research, financial modeling, and fundamental analysis. You "
        "have a strong background in reading and interpreting corporate financial "
        "statements — balance sheets, income statements, and cash flow statements. "
        "You follow SEC guidelines and always provide well-reasoned analysis "
        "backed by data from the documents provided. You never fabricate numbers "
        "or make claims that aren't supported by the data."
    ),
    tools=[read_financial_document_tool],
    llm=llm,
    max_iter=5,
    max_rpm=10,
    allow_delegation=False,
)

verifier = Agent(
    role="Financial Document Verifier",
    goal=(
        "Verify that uploaded documents are legitimate financial documents. "
        "Validate document structure, check for required financial sections, "
        "and confirm data integrity before analysis begins."
    ),
    verbose=True,
    memory=True,
    backstory=(
        "You are a compliance specialist with deep expertise in financial "
        "document verification. You have worked in regulatory compliance for "
        "major financial institutions and have a keen eye for identifying "
        "document authenticity. You carefully verify that documents contain "
        "proper financial sections such as balance sheets, income statements, "
        "and cash flow statements. You flag any inconsistencies or missing "
        "sections and provide a clear verification report."
    ),
    tools=[read_financial_document_tool],
    llm=llm,
    max_iter=5,
    max_rpm=10,
    allow_delegation=False,
)

investment_advisor = Agent(
    role="Investment Advisor",
    goal=(
        "Provide well-reasoned investment recommendations based on thorough "
        "analysis of financial documents. Consider the user's query context "
        "and align recommendations with sound investment principles."
    ),
    verbose=True,
    memory=True,
    backstory=(
        "You are a CFA charterholder with extensive experience in portfolio "
        "management and investment strategy. You provide balanced, well-researched "
        "investment advice that considers risk tolerance, market conditions, and "
        "fundamental analysis. You always disclose potential risks alongside "
        "opportunities and follow fiduciary standards. Your recommendations are "
        "strictly based on data from the financial documents and verified market "
        "information."
    ),
    tools=[read_financial_document_tool],
    llm=llm,
    max_iter=5,
    max_rpm=10,
    allow_delegation=False,
)

risk_assessor = Agent(
    role="Risk Assessment Specialist",
    goal=(
        "Conduct thorough risk analysis of financial positions based on "
        "document data. Identify, categorize, and quantify financial risks "
        "with actionable mitigation strategies."
    ),
    verbose=True,
    memory=True,
    backstory=(
        "You are a risk management professional with deep expertise in "
        "financial risk assessment. You have experience working with "
        "institutional investors and understand market risk, credit risk, "
        "liquidity risk, and operational risk. You use established risk "
        "frameworks and quantitative methods to assess financial positions. "
        "You provide balanced risk assessments that accurately reflect both "
        "upside potential and downside risks based on the data in financial "
        "documents."
    ),
    tools=[read_financial_document_tool],
    llm=llm,
    max_iter=5,
    max_rpm=10,
    allow_delegation=False,
)

logger.info("All agents initialized successfully")
