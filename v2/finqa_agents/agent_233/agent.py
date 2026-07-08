import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# smolagents imports – expected to be available in the evaluation environment
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for this script to run. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business logic (augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_quarterly_obligation,
    compute_percentage_increase,
    format_percentage,
    sum_obligation_adjustments,
    get_total_annual_revenue,
    compute_absolute_difference,
    list_available_quarters,
)

# ---------------------------------------------------------------------------
# Tool wrappers exposed to the LLM agent
# ---------------------------------------------------------------------------


@_make_tool
def get_quarterly_obligation_tool(year: int, quarter: str) -> float:
    """Return the asset-retirement obligation for the given *year*/*quarter*.

    Args:
        year: Calendar year (e.g. 2009).
        quarter: Fiscal quarter – one of "Q1", "Q2", "Q3", or "Q4" (case-sensitive).

    Returns:
        The obligation balance in **millions of USD** recorded at the *end* of
        the specified quarter.
    """
    return get_quarterly_obligation(year, quarter)


@_make_tool
def compute_percentage_increase_tool(new_value: float, old_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value: The more recent (or “after”) numeric value.
        old_value: The earlier (or “before”) numeric value.

    Returns:
        The percentage increase expressed as a floating-point number.  For
        example, passing ``110`` and ``100`` yields ``10.0``.
    """
    return compute_percentage_increase(new_value, old_value)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format a floating-point *value* as a percentage string.

    Args:
        value: The raw percentage (e.g. ``14.2857``).
        decimals: Number of digits to keep after the decimal point (default 1).

    Returns:
        A string such as ``"14.3%"``.
    """
    return format_percentage(value, decimals)


# ----------------------------- Distractor tools ----------------------------


@_make_tool
def sum_obligation_adjustments_tool(year: int) -> float:
    """Return the *net* adjustments booked in the specified year.

    Args:
        year: Fiscal year (e.g. 2008).

    Returns:
        Net adjustment amount in millions of USD.  (This value is *not* needed
        for answering the main question – it exists only as noise.)
    """
    return sum_obligation_adjustments(year)


@_make_tool
def get_total_annual_revenue_tool(year: int) -> float:
    """Fetch the company’s total revenue for a given year.

    Args:
        year: Fiscal year.

    Returns:
        Revenue in millions of USD.  Purely a distraction.
    """
    return get_total_annual_revenue(year)


@_make_tool
def compute_absolute_difference_tool(a: float, b: float) -> float:
    """Absolute numerical difference helper.

    Args:
        a: First numeric value.
        b: Second numeric value.

    Returns:
        ``|a − b|``
    """
    return compute_absolute_difference(a, b)


@_make_tool
def list_available_quarters_tool(year: int) -> List[str]:
    """List the quarters for which obligation data exists in the DB.

    Args:
        year: Fiscal year.

    Returns:
        A list such as ``["Q1", "Q2", "Q3", "Q4"]`` (order not guaranteed).
    """
    return list_available_quarters(year)


# ---------------------------------------------------------------------------
# Helper to construct the ToolCallingAgent instance
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Wire our tools into a *smolagents* ToolCallingAgent and return it."""

    tool_registry = [
        get_quarterly_obligation_tool,
        compute_percentage_increase_tool,
        format_percentage_tool,
        # – noise / distraction tools –
        sum_obligation_adjustments_tool,
        get_total_annual_revenue_tool,
        compute_absolute_difference_tool,
        list_available_quarters_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=llm,
        max_steps=12,
        verbosity_level=20,  # so that tool calls appear in the verbose log
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple imperative script
    """Run the agent on a supplied system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Execute the QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Where to write the agent’s *final* answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to write the full reasoning / tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
