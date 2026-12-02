import os
from typing import Literal
from dotenv import load_dotenv
from pydantic import BaseModel, Field

from langchain.agents import create_agent
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from tenacity import (
    retry,
    retry_if_exception,
    wait_random_exponential,
    stop_after_attempt,
)

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("GEMINI_API_KEY is missing from .env")

llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    max_retries=0,
    google_api_key=api_key,
)


# ── Structured Schemas for Agentic Routing ───────────────────────────────────

class OrchestratorDecision(BaseModel):
    next_action: Literal["search_more", "scrape_url", "write_report"] = Field(
        description=(
            "Choose 'search_more' if no search results exist yet or new angles are needed, "
            "'scrape_url' to extract full text from a promising URL found in search results, "
            "or 'write_report' only after both searching AND scraping at least one primary URL."
        )
    )
    instruction: str = Field(
        description="Specific search query, exact URL to scrape, or focus instructions for the writer."
    )


class CriticEvaluation(BaseModel):
    score: int = Field(ge=1, le=10, description="Quality score from 1 to 10.")
    decision: Literal["approve", "revise_writing", "need_more_research"] = Field(
        description=(
            "Choose 'approve' if score >= 8, "
            "'revise_writing' if structure/clarity/depth needs work using existing research, "
            "or 'need_more_research' if facts or sources are missing."
        )
    )
    strengths: list[str] = Field(description="List of specific strengths in the report.")
    areas_to_improve: list[str] = Field(description="List of actionable improvements needed.")
    verdict: str = Field(description="One-line summary verdict.")


# ── MCP-Powered Tool-Using Agents ────────────────────────────────────────────

def build_search_agent(mcp_tools: list):
    return create_agent(
        model=llm,
        tools=mcp_tools,
    )


def build_reader_agent(mcp_tools: list):
    return create_agent(
        model=llm,
        tools=mcp_tools,
    )


def build_delivery_agent(email_tools: list):
    return create_agent(
        model=llm,
        tools=email_tools,
    )


# ── Autonomous Director / Orchestrator ───────────────────────────────────────

orchestrator_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are an autonomous research director. Follow this research discipline:\n"
        "1. If no search has been done yet, choose 'search_more'.\n"
        "2. Once search results with URLs are available and no URL has been scraped yet, "
        "you MUST choose 'scrape_url' and specify the best URL from the search results.\n"
        "3. Do not scrape the same URL twice.\n"
        "4. Only choose 'write_report' after you have BOTH search results AND scraped page content."
    ),
    (
        "human",
        """Topic: {topic}
Research Steps Completed: {search_count}

Search Summaries Gathered:
{search_notes}

Scraped Page Content Gathered:
{scraped_notes}

Critic Feedback (if returning from review):
{feedback}

Decide the next action."""
    ),
])

orchestrator_chain = orchestrator_prompt | llm.with_structured_output(OrchestratorDecision)


# ── Writer Chain ─────────────────────────────────────────────────────────────

writer_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are an expert research writer. Write clear, structured, and insightful reports."
    ),
    (
        "human",
        """Write or revise a detailed research report on the topic below.

Topic: {topic}

Research Gathered:
{research}

Previous Draft (if revising):
{previous_draft}

Critic Feedback to Address (if revising):
{feedback}

Structure the report as:
- Introduction
- Key Findings (minimum 3 well-explained points)
- Conclusion
- Sources (list all URLs found in the research)

Be detailed, factual, and professional."""
    ),
]).partial(
    previous_draft="None (First Draft)",
    feedback="None (First Draft)",
)

writer_chain = writer_prompt | llm | StrOutputParser()


# ── Critic Chain ─────────────────────────────────────────────────────────────

critic_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are a sharp and constructive research critic. "
        "Be honest, strict, and specific. Only approve reports (score >= 8) "
        "that are thorough, well-structured, and properly cite source URLs."
    ),
    (
        "human",
        """Review the research report below for the topic '{topic}' and evaluate it strictly.

Report:
{report}"""
    ),
])

critic_chain = critic_prompt | llm.with_structured_output(CriticEvaluation)


# ── Async Retry Helper ───────────────────────────────────────────────────────

def is_retryable_gemini_error(exception):
    error_message = str(exception).lower()
    retryable_errors = [
        "503",
        "504",
        "429",
        "service_unavailable",
        "deadline_exceeded",
        "resource_exhausted",
        "rate limit",
    ]
    return any(error in error_message for error in retryable_errors)


@retry(
    retry=retry_if_exception(is_retryable_gemini_error),
    wait=wait_random_exponential(multiplier=1, min=2, max=20),
    stop=stop_after_attempt(3),
    reraise=True,
)
async def ainvoke_with_rate_limit_retry(runnable, payload):
    return await runnable.ainvoke(payload)