"""
task.py - CrewAI task definitions for the financial analysis pipeline.

Each task maps to a specific agent and defines:
- What the agent should do (description)
- What the output should look like (expected_output)
- Which tools are available for the task

Tasks run sequentially: verification → analysis → investment → risk.
"""

from crewai import Task
from agents import financial_analyst, verifier, investment_advisor, risk_assessor
from tools import read_financial_document_tool

# ---------------------------------------------------------------------------
# Task 1: Document Verification
# ---------------------------------------------------------------------------
# Runs first to confirm the uploaded file is a valid financial document
# before the other agents spend time analyzing it.
# ---------------------------------------------------------------------------
verification = Task(
    description=(
        "Verify that the uploaded document is a legitimate financial document.\n"
        "1. Read the document using the provided tool.\n"
        "2. Check for standard financial sections (balance sheet, income statement, cash flow).\n"
        "3. Verify the document contains numerical financial data.\n"
        "4. Confirm the document structure matches official financial report formats.\n"
        "5. Report any issues or anomalies found."
    ),
    expected_output=(
        "A verification report including:\n"
        "- Document type identification (10-K, 10-Q, annual report, earnings update, etc.)\n"
        "- Confirmation of key financial sections present\n"
        "- Data integrity check results\n"
        "- Any anomalies or concerns flagged\n"
        "- Overall verification status (VERIFIED / NEEDS REVIEW / REJECTED)"
    ),
    agent=verifier,
    tools=[read_financial_document_tool],
    async_execution=False,
)

# ---------------------------------------------------------------------------
# Task 2: Financial Analysis
# ---------------------------------------------------------------------------
# Core analysis task — extracts metrics, identifies trends, and answers
# the user's specific query with data-backed insights.
# ---------------------------------------------------------------------------
analyze_financial_document = Task(
    description=(
        "Analyze the financial document to answer the user's query: {query}\n"
        "1. Read and thoroughly examine the financial document using the provided tool.\n"
        "2. Extract key financial metrics including revenue, net income, EPS, margins, and growth rates.\n"
        "3. Identify significant trends, strengths, weaknesses, and notable changes.\n"
        "4. Provide a comprehensive analysis addressing the user's specific query.\n"
        "5. Support all conclusions with specific data points from the document."
    ),
    expected_output=(
        "A comprehensive financial analysis report including:\n"
        "- Executive Summary with key findings\n"
        "- Detailed financial metrics (revenue, profit margins, EPS, debt ratios)\n"
        "- Year-over-year or quarter-over-quarter comparisons where available\n"
        "- Key strengths and concerns identified from the data\n"
        "- Direct answers to the user's specific query\n"
        "- All data points cited from the actual document"
    ),
    agent=financial_analyst,
    tools=[read_financial_document_tool],
    async_execution=False,
)

# ---------------------------------------------------------------------------
# Task 3: Investment Recommendations
# ---------------------------------------------------------------------------
# Builds on the analysis to provide actionable investment guidance
# with appropriate risk disclaimers.
# ---------------------------------------------------------------------------
investment_analysis = Task(
    description=(
        "Based on the financial analysis, provide investment recommendations "
        "for the user's query: {query}\n"
        "1. Review the financial data and analysis from the previous task.\n"
        "2. Evaluate the company's financial health, growth prospects, and competitive position.\n"
        "3. Assess valuation metrics and compare with industry benchmarks where possible.\n"
        "4. Provide clear, actionable investment recommendations with supporting rationale.\n"
        "5. Include appropriate risk disclaimers and note that this is not personalized financial advice."
    ),
    expected_output=(
        "A structured investment recommendation report including:\n"
        "- Investment thesis summary (bull case and bear case)\n"
        "- Key financial strengths supporting the investment\n"
        "- Potential risks and concerns to monitor\n"
        "- Valuation assessment based on available metrics\n"
        "- Clear recommendation with confidence level\n"
        "- Important disclaimers about investment risk\n"
        "- All recommendations backed by data from the financial document"
    ),
    agent=investment_advisor,
    tools=[read_financial_document_tool],
    async_execution=False,
)

# ---------------------------------------------------------------------------
# Task 4: Risk Assessment
# ---------------------------------------------------------------------------
# Final step — evaluates all financial risks and provides mitigation
# strategies based on the document data.
# ---------------------------------------------------------------------------
risk_assessment = Task(
    description=(
        "Conduct a comprehensive risk assessment based on the financial document "
        "for the user's query: {query}\n"
        "1. Identify and categorize all financial risks (market, credit, liquidity, operational).\n"
        "2. Assess the severity and likelihood of each identified risk.\n"
        "3. Evaluate the company's risk management practices based on the document.\n"
        "4. Provide actionable risk mitigation strategies.\n"
        "5. Summarize the overall risk profile."
    ),
    expected_output=(
        "A detailed risk assessment report including:\n"
        "- Risk categories identified (market, credit, liquidity, operational)\n"
        "- Severity and likelihood rating for each risk\n"
        "- Key risk indicators from the financial data\n"
        "- Debt-to-equity and other leverage metrics\n"
        "- Cash flow adequacy assessment\n"
        "- Recommended risk mitigation strategies\n"
        "- Overall risk rating with justification\n"
        "- All assessments backed by data from the financial document"
    ),
    agent=risk_assessor,
    tools=[read_financial_document_tool],
    async_execution=False,
)