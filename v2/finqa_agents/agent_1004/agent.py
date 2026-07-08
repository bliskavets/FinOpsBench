import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install via 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (imported from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_reporting_months,
    get_period_id,
    get_repurchase_summary,
    get_daily_close_prices,
    get_average_prices_for_months,
    compute_range,
    executive_compensation_for,
)

###############################################################################
# Tool wrappers – every helper function is exposed to the LLM via smolagents #
###############################################################################


@_make_tool
def list_reporting_months_tool(year: int) -> List[str]:
    """Return all month names that appear in the *reporting_periods* table.

    Args:
        year: Calendar year to query (e.g., 2012).

    Returns:
        A list of month names as lower-case strings ordered by month number.
    """
    return list_reporting_months(year)


@_make_tool
def get_period_id_tool(month_name: str, year: int = 2012) -> int:
    """Convert a month name such as ``"october"`` into its unique identifier.

    Args:
        month_name: Month to look up (case-insensitive).
        year: Calendar year of the month (defaults to 2012).

    Returns:
        The primary-key *id* of that month in the database.
    """
    return get_period_id(month_name, year)


@_make_tool
def get_repurchase_summary_tool(period_id: int) -> Dict[str, Any]:
    """Fetch the *repurchase_summary* record for a reporting period.

    Args:
        period_id: Primary-key identifier of the reporting period.

    Returns:
        A dictionary containing keys ``total_shares_purchased``,
        ``avg_price_paid``, ``shares_public_program`` and
        ``max_shares_remaining``.
    """
    return get_repurchase_summary(period_id)


@_make_tool
def get_daily_close_prices_tool(period_id: int) -> List[float]:
    """Return the daily *close* prices stored for the specified period.

    Args:
        period_id: Identifier obtained via ``get_period_id``.

    Returns:
        A list of closing prices for that period.  (Note: this information is
        *not* required to answer the target question; it exists mainly as a
        decoy.)
    """
    return get_daily_close_prices(period_id)


@_make_tool
def get_average_prices_for_months_tool(month_names: List[str], year: int = 2012) -> List[float]:
    """Convenience helper that directly returns *avg_price_paid* for months.

    Args:
        month_names: List of month names (e.g., ["october", "november" …]).
        year: Calendar year they belong to (defaults to 2012).

    Returns:
        A list of *avg_price_paid* floats corresponding 1-to-1 with
        ``month_names``.
    """
    return get_average_prices_for_months(month_names, year)


@_make_tool
def compute_range_tool(values: List[float]) -> float:
    """Compute the mathematical range of a list of numbers.

    Args:
        values: Numeric list for which to compute ``max(values) – min(values)``.

    Returns:
        The range rounded to two decimal places.
    """
    return compute_range(values)


@_make_tool
def executive_compensation_for_tool(name_substr: str) -> List[Tuple[str, int, float, float]]:
    """Retrieve executive-compensation records that match a substring.

    Args:
        name_substr: Sub-string to match within executive names.

    Returns:
        A list of tuples ``(exec_name, year, cash_bonus, stock_award)``.
        This tool is a deliberate distraction and not needed for the answer.
    """
    return executive_compensation_for(name_substr)


###############################################################################
# Helper that constructs the agent                                            #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a *smolagents* ToolCallingAgent wired to our tools.

    Args:
        model_name: Chat-model identifier (e.g., ``gpt-3.5-turbo-0613``).
        api_key: API key for the model provider.
        api_base: Optional custom base URL for OpenAI-compatible endpoints.

    Returns:
        A configured ``ToolCallingAgent`` instance ready for ``run()``.
    """

    tool_objects: List[Tool] = [
        list_reporting_months_tool,
        get_period_id_tool,
        get_repurchase_summary_tool,
        get_daily_close_prices_tool,
        get_average_prices_for_months_tool,
        compute_range_tool,
        executive_compensation_for_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=1,  # keep stdout minimal for automated evaluation
        return_full_result=True,
    )


###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:
    """Execute the LLM agent from the command line."""

    parser = argparse.ArgumentParser(description="Run the stock-price-range agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file which will contain the agent's reasoning steps & tool call history.",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()