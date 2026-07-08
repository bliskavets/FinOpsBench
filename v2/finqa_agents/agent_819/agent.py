import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as e:  # pragma: no cover – evaluation environment should have it
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install it with\n        `pip install smolagents` before running this script.") from e

# ---------------------------------------------------------------------------
# Domain-specific logic – import the functions that actually hit the DB
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_years_with_interest_income,
    list_segments_for_year,
    get_interest_income_amount,
    sum_numbers,
    # Distractors (kept on purpose to enlarge the search-space)
    list_available_metrics_for_year_segment,
    get_segment_metric,
    get_company_metric,
)

# ---------------------------------------------------------------------------
#                       THIN WRAPPERS EXPOSED AS TOOLS
# ---------------------------------------------------------------------------
# smolagents inspects the *docstrings* to auto-generate JSON schemas.  Each
# argument appearing in the signature **must** be documented under an "Args:" 
# section, otherwise an exception is thrown.  We therefore use Google-style
# docstrings with explicit Args/Returns blocks for every wrapper.


@_tool
def list_all_years_with_interest_income_tool() -> List[int]:
    """Return every distinct fiscal year for which interest-income data exist.

    Returns:
        A list of years (e.g., ``[2010, 2011, 2012]``).
    """
    return list_all_years_with_interest_income()


@_tool
def list_segments_for_year_tool(year: int) -> List[str]:
    """Return the business segments that contain interest-income data.

    Args:
        year: Fiscal year of interest (e.g., ``2011``).

    Returns:
        A list of segment names for the requested year.
    """
    return list_segments_for_year(year)


@_tool
def get_interest_income_amount_tool(year: int, segment: str) -> float:
    """Fetch the interest-income amount (in millions) for *year* and *segment*.

    Args:
        year: Fiscal year (e.g., ``2012``).
        segment: Business segment name (e.g., ``"Consumer"``).

    Returns:
        Interest-income expressed in millions of USD.
    """
    return get_interest_income_amount(year, segment)


@_tool
def sum_numbers_tool(numbers: List[float]) -> float:
    """Return the arithmetic sum of a list of numeric values.

    Args:
        numbers: A list of floats to be summed.

    Returns:
        The numeric sum as a float.
    """
    return sum_numbers(numbers)

# -------------------------- Distractor wrappers ---------------------------


@_tool
def list_available_metrics_for_year_segment_tool(year: int, segment: str) -> List[str]:
    """List other (non-interest-income) financial metrics for a segment.

    Args:
        year: Fiscal year.
        segment: Business segment name.

    Returns:
        The metric names available for the given (year, segment) tuple.
    """
    return list_available_metrics_for_year_segment(year, segment)


@_tool
def get_segment_metric_tool(year: int, segment: str, metric: str) -> float:
    """Return the numeric amount for an arbitrary per-segment metric.

    Args:
        year: Fiscal year.
        segment: Business segment.
        metric: Metric name (e.g., ``"fee_income"``).

    Returns:
        The metric amount as a float.
    """
    return get_segment_metric(year, segment, metric)


@_tool
def get_company_metric_tool(year: int, metric: str) -> float:
    """Return a company-level metric (pure noise for this particular task).

    Args:
        year: Fiscal year.
        metric: Name of the company-level metric.

    Returns:
        The metric amount in millions of USD.
    """
    return get_company_metric(year, metric)


# ---------------------------------------------------------------------------
#                           AGENT CONSTRUCTION
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create an instance of *ToolCallingAgent* wired to all wrappers."""

    tool_registry = [
        # Core tools
        list_all_years_with_interest_income_tool,
        list_segments_for_year_tool,
        get_interest_income_amount_tool,
        sum_numbers_tool,
        # Distractors
        list_available_metrics_for_year_segment_tool,
        get_segment_metric_tool,
        get_company_metric_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=10,            # More than enough for 2-hop aggregation
        verbosity_level=0,       # Keep stdout clean; we log to file instead
        return_full_result=True, # We need the full trace for debugging
    )


# ---------------------------------------------------------------------------
#                              CLI ENTRY-POINT
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI
    parser = argparse.ArgumentParser(
        description="Run the LLM agent on the synthetic finance environment.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's *final answer* will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full agent run (messages, etc.)")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional for Azure / local gateways)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build the agent and run
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "answer": result.output.strip(),
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
