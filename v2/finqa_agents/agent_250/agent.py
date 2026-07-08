import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

from smolagents import Tool, ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as _wrap_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_companies,
    list_years_for_company,
    get_quarterly_net_revenues,
    calculate_annual_net_revenue,
    get_variance_breakdown,
    list_variance_categories,
)

# ---------------------------------------------------------------------------
# Wrap raw Python functions so the LLM can call them through smolagents
# ---------------------------------------------------------------------------

@_wrap_tool
def list_available_companies_tool() -> List[str]:
    """Return all company names present in the finance database.

    Returns:
        List[str]: Alphabetically-sorted company names.
    """
    return list_available_companies()


@_wrap_tool
def list_years_for_company_tool(company_name: str) -> List[int]:
    """List every fiscal year for which quarterly revenue data exist.

    Args:
        company_name (str): Exact company name (e.g., "Entergy Texas, Inc.").

    Returns:
        List[int]: Sorted list of fiscal years (e.g., [2007, 2008]).
    """
    return list_years_for_company(company_name)


@_wrap_tool
def get_quarterly_net_revenues_tool(company_name: str, year: int) -> List[float]:
    """Fetch the quarterly net-revenue figures for a given company and year.

    Args:
        company_name (str): Company whose data to retrieve.
        year (int): Fiscal year (e.g., 2008).

    Returns:
        List[float]: Net revenue values for Q1→Q4 (millions of USD).
    """
    return get_quarterly_net_revenues(company_name, year)


@_wrap_tool
def calculate_annual_net_revenue_tool(company_name: str, year: int) -> float:
    """Return the total *annual* net revenue for the specified company & year.

    Args:
        company_name (str): Company name.
        year (int): Fiscal year.

    Returns:
        float: Annual net revenue (in millions of USD, one-decimal precision).
    """
    return calculate_annual_net_revenue(company_name, year)


# --- additional, non-essential tools (decoys) --------------------------------

@_wrap_tool
def get_variance_breakdown_tool(company_name: str, year: int) -> List[Tuple[str, float]]:
    """Provide (category, amount) pairs explaining revenue variance.

    Args:
        company_name (str): Company name.
        year (int): Fiscal year whose variance data to retrieve.

    Returns:
        List[Tuple[str, float]]: Each tuple contains a variance category name
            and its amount in millions of USD.
    """
    return get_variance_breakdown(company_name, year)


@_wrap_tool
def list_variance_categories_tool(company_name: str, year: int) -> List[str]:
    """List only the variance-category names recorded for a given year.

    Args:
        company_name (str): Company name.
        year (int): Fiscal year.

    Returns:
        List[str]: Variance category names.
    """
    return list_variance_categories(company_name, year)


# ---------------------------------------------------------------------------
# Helper to construct a ToolCallingAgent wired up to all wrappers
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a smolagents ToolCallingAgent."""

    tool_objs: List[Tool] = [
        list_available_companies_tool,
        list_years_for_company_tool,
        get_quarterly_net_revenues_tool,
        calculate_annual_net_revenue_tool,
        get_variance_breakdown_tool,
        list_variance_categories_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,
        verbosity_level=20,  # produce detailed trace for debugging
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the QA agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool calls",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    final_answer: str = str(agent_result.output).strip()
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": agent_result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()