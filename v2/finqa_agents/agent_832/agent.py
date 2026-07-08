import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – the eval env provides smolagents
    raise ImportError(
        "The 'smolagents' package is required but not installed.\n"
        "Install it with `pip install smolagents`.\nOriginal error: " + str(exc)
    )

# ---------------------------------------------------------------------------
# Domain-specific logic imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies as _list_companies,
    get_company_sector as _get_company_sector,
    get_baseline_investment as _get_baseline_investment,
    list_metric_names as _list_metric_names,
    get_years_available_for_company as _get_years_available_for_company,
    get_metric_value as _get_metric_value,
    calculate_percentage_return as _calculate_percentage_return,
    get_monthly_return as _get_monthly_return,
    get_dividend_yield as _get_dividend_yield,
)

###############################################################################
# Tool wrappers – exposed to the LLM via smolagents
###############################################################################

@_make_tool
def list_companies() -> List[str]:
    """Return the list of all company / index names stored in the database.

    Returns:
        List[str]: Every distinct name from the *companies* table ordered
        alphabetically.
    """
    return _list_companies()


@_make_tool
def get_company_sector(company: str) -> str:
    """Return the sector for the supplied company.

    Args:
        company (str): Exact name of the company / index as returned by
            ``list_companies``.

    Returns:
        str: The sector that is stored for the given company.
    """
    return _get_company_sector(company)


@_make_tool
def get_baseline_investment() -> float:
    """Return the baseline (initial) investment amount.

    In this scenario the disclosure always assumes that **$100** were invested
    on the starting date.

    Returns:
        float: The starting investment amount (100.0).
    """
    return _get_baseline_investment()


@_make_tool
def list_metric_names() -> List[str]:
    """Return every metric name available in the database.

    Examples include ``cumulative_value``, ``monthly_return`` and
    ``dividend_yield``.

    Returns:
        List[str]: All metric names ordered alphabetically.
    """
    return _list_metric_names()


@_make_tool
def get_years_available_for_company(company: str, metric_name: str = "cumulative_value") -> List[int]:
    """Return the years for which data is available for *company* & *metric*.

    Args:
        company (str): Exact company / index name.
        metric_name (str, optional): Metric of interest (defaults to
            ``"cumulative_value"``).

    Returns:
        List[int]: Sorted list of fiscal years that contain the requested data.
    """
    return _get_years_available_for_company(company, metric_name)


@_make_tool
def get_metric_value(company: str, year: int, metric_name: str) -> float:
    """Return the numeric *metric* value for *company* in *year*.

    Args:
        company (str): Exact company / index name.
        year (int): Fiscal year (e.g. 2016).
        metric_name (str): Name of the metric (for this task, typically
            ``"cumulative_value"``).

    Returns:
        float: The value stored in the database.
    """
    return _get_metric_value(company, year, metric_name)


@_make_tool
def calculate_percentage_return(initial_amount: float, final_amount: float) -> float:
    """Compute the percentage return between *initial_amount* and *final_amount*.

    The result is rounded to the nearest whole number, consistent with the
    formatting used in typical investor disclosures.

    Args:
        initial_amount (float): The starting investment amount (e.g. 100.0).
        final_amount (float): The ending value of the investment (e.g. 265.06).

    Returns:
        float: Percentage return (e.g. **165.0** for a 165 % gain).
    """
    return _calculate_percentage_return(initial_amount, final_amount)

# ---------------------------------------------------------------------------
# Decoy / supplementary tools – present to increase reasoning complexity
# ---------------------------------------------------------------------------

@_make_tool
def get_monthly_return(company: str, year: int) -> float:
    """Return a monthly return figure for *company* in *year* (decoy tool).

    Args:
        company (str): Exact company / index name.
        year (int): Fiscal year.

    Returns:
        float: A synthetic monthly return percentage.
    """
    return _get_monthly_return(company, year)


@_make_tool
def get_dividend_yield(company: str, year: int) -> float:
    """Return the dividend yield for *company* in *year* (decoy tool).

    Args:
        company (str): Exact company / index name.
        year (int): Fiscal year.

    Returns:
        float: Dividend yield as a percentage.
    """
    return _get_dividend_yield(company, year)

###############################################################################
# Helper to build the ToolCallingAgent
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent wired to our finance tools.

    Args:
        model_name (str): The chat model identifier (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key (Optional[str]): API key for the chosen LLM provider.
        api_base (Optional[str]): Alternative API base URL if required.

    Returns:
        ToolCallingAgent: Configured agent ready to handle the prompt.
    """

    tool_objects = [
        list_companies,
        get_company_sector,
        get_baseline_investment,
        list_metric_names,
        get_years_available_for_company,
        get_metric_value,
        calculate_percentage_return,
        # Decoy tools
        get_monthly_return,
        get_dividend_yield,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # Higher verbosity helps debugging & will be captured in --output_verbose
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    """Run the tool-calling agent on the supplied system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the agent system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with detailed agent trace & answer")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use (forwarded to OpenAIModel)")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ---------------------------------------------------------------------
    prompt_text = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ---------------------------------------------------------------------
    # 2️⃣  Build agent & run
    # ---------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(prompt_text)
    # result is a smolagents.AgentResult containing .output and .messages

    final_answer: str = result.output.strip()

    # ---------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
