import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional, Union

# ---------------------------------------------------------------------------
# Third-party dependency (smolagents) ----------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed.\n"
        "Install it via `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (our augmented tool layer) -------------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_purchase_periods,
    get_period_shares,
    add,
    percent_change,
    get_random_market_price,         # distractor
    count_active_espp_participants,  # distractor
)

# ---------------------------------------------------------------------------
# Wrap each Python callable with smolagents' @tool decorator -----------------
# A *proper* doctring is mandatory for JSON-schema auto-generation.
# ---------------------------------------------------------------------------


@_make_tool
def list_purchase_periods_tool(year: int) -> List[Tuple[int, float]]:
    """Return semi-annual employee share-purchase data for *year*.

    Args:
        year: Fiscal year to query (e.g. ``2008``).

    Returns:
        A list of tuples ``(period_id, shares_million)`` sorted by ``period_id``.
    """
    return list_purchase_periods(year)


@_make_tool
def get_period_shares_tool(year: int, period_id: int) -> float:
    """Return the *shares_million* value for a single purchase period.

    Args:
        year: Fiscal year (e.g. ``2009``).
        period_id: Semi-annual period identifier (``1`` or ``2``).

    Returns:
        The amount of shares (in millions) bought by employees in that period.
    """
    return get_period_shares(year, period_id)


@_make_tool
def add_tool(values: List[Union[int, float]]) -> float:
    """Aggregate *values* by simple addition.

    Args:
        values: A list of numbers that should be summed together.

    Returns:
        The arithmetic sum of all supplied ``values`` as a floating-point number.
    """
    return add(values)


@_make_tool
def percent_change_tool(new_value: float, old_value: float) -> str:
    """Compute the percentage change from ``old_value`` to ``new_value``.

    Args:
        new_value: The newer value.
        old_value: The baseline (older) value.

    Returns:
        Percent change rounded to the nearest whole percent and formatted with
        a trailing percent sign, e.g. ``"56%"``.
    """
    return percent_change(new_value, old_value)


# ------------------------------  Distractor tools  --------------------------


@_make_tool
def get_random_market_price_tool(sample_date: str) -> float:
    """Fetch an irrelevant closing share price for *sample_date*.

    Args:
        sample_date: ISO date string (YYYY-MM-DD).

    Returns:
        Closing price (USD) for the given date from the *daily_market_prices*
        table.  This information is **not** needed for the main task.
    """
    return get_random_market_price(sample_date)


@_make_tool
def count_active_espp_participants_tool(country: Optional[str] = None) -> int:
    """Count active participants in the ESPP programme (decoy helper).

    Args:
        country: Optional two-letter country code to filter by (e.g. ``"US"``).
                  If omitted, counts participants across all countries.

    Returns:
        Number of active ESPP participants that match the optional filter.
    """
    return count_active_espp_participants(country)


# ---------------------------------------------------------------------------
# Build the ToolCallingAgent -------------------------------------------------
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to all defined tools."""

    tool_registry = [
        list_purchase_periods_tool,
        get_period_shares_tool,
        add_tool,
        percent_change_tool,
        # -- distractors ----------------------------------------------------
        get_random_market_price_tool,
        count_active_espp_participants_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=12,
        verbosity_level=20,  # capture reasoning + tool calls
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point ------------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument(
        "--system_prompt_file", required=True, help="Path to the system-prompt text file"
    )
    parser.add_argument("--output", required=True, help="Path to write the agent's answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing verbose agent output (reasoning + tool calls)",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt --------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent & obtain answer ----------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist answer & verbose trace -------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
