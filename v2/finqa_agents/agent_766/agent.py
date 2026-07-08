import argparse
import json
import os
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: ``smolagents``
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool
except ImportError as exc:  # pragma: no cover – evaluation infra expected to have it
    raise ImportError(
        "The 'smolagents' package is required. Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    list_available_years_for_company,
    list_rental_categories_for_company,
    get_rental_amount,
    get_random_financial_quote,
)

# ---------------------------------------------------------------------------
# Wrap raw Python functions with @tool so *smolagents* can expose them to the LLM.
# The docstrings **must** describe every argument so that JSON schemas can be
# generated automatically – omission was the source of the previous crash.
# ---------------------------------------------------------------------------


@tool
def list_companies_tool() -> List[str]:
    """Return every company recorded in the database.

    Returns:
        A list of company names in alphabetical order.
    """

    return list_companies()


@tool
def list_available_years_for_company_tool(company: str) -> List[int]:
    """Return fiscal years that contain *any* rental-expense data for a company.

    Args:
        company: Exact company name (case sensitive) for which years should be
            returned.

    Returns:
        A list of fiscal years sorted in descending (latest-first) order.
    """

    return list_available_years_for_company(company)


@tool
def list_rental_categories_for_company_tool(company: str) -> List[str]:
    """Return all rental-expense category names that appear for *company*.

    Args:
        company: Exact company name whose rental-expense categories are
            requested.

    Returns:
        A list of category names sorted alphabetically.
    """

    return list_rental_categories_for_company(company)


@tool
def get_rental_amount_tool(company: str, category: str, year: int) -> float:
    """Return the amount (in millions) for a company / category / year triple.

    Args:
        company: Exact company name.
        category: Rental-expense category name (e.g., "contingent rental").
        year: Fiscal year (e.g., 2008).

    Returns:
        The numeric amount in millions of U.S. dollars.
    """

    return get_rental_amount(company, category, year)


@tool
def get_random_financial_quote_tool() -> str:
    """Return a random motivational finance quote (pure distraction).

    Returns:
        An inspirational quote about investing/finance.
    """

    return get_random_financial_quote()


# ---------------------------------------------------------------------------
# Helper to build the agent object
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a *smolagents* ToolCallingAgent wired up to our finance tools."""

    tool_objects = [
        list_companies_tool,
        list_available_years_for_company_tool,
        list_rental_categories_for_company_tool,
        get_rental_amount_tool,
        get_random_financial_quote_tool,  # deliberate noise
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,  # keep reasoning trace for debugging
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point – required by the task spec
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Run the LLM agent on the synthetic finance scenario.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI / Azure chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env var OPENAI_API_KEY if omitted)")
    parser.add_argument("--api_base", default=None, help="Alternate base URL for the OpenAI-compatible API")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Load system prompt
    # ---------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # ---------------------------------------------------------------------
    # 2️⃣  Create and run the agent
    # ---------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)
    answer_text: str = str(result.output).strip()

    # ---------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ---------------------------------------------------------------------
    Path(args.output).write_text(answer_text)

    verbose_payload = {
        "answer": answer_text,
        "messages": result.messages,
    }
    os.makedirs(os.path.dirname(args.output_verbose) or ".", exist_ok=True)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()