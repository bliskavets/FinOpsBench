import argparse
import json
import os
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – expected in eval env
    raise ImportError(
        "This script needs the `smolagents` package. Install it with\n"
        "    pip install smolagents\n"
        "before running."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific DB generator & tool layer
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import create_augmented_db
from tools_augmented import (
    list_quarters_for_year,
    get_quarterly_gain_and_loss_days,
    get_total_gain_trading_days_for_year,
    get_total_loss_trading_days_for_year,
    get_daily_pnl_row_count,
    get_sum_pnl_amount_for_quarter,
)

DB_PATH = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Helper – build DB once (idempotent)
# ---------------------------------------------------------------------------

def _ensure_db() -> None:
    """Create the augmented SQLite database if it is missing.

    The generator is deterministic so it is safe to call every run.
    """
    if (not os.path.exists(DB_PATH)) or os.path.getsize(DB_PATH) < 1024:
        create_augmented_db(DB_PATH)


# ---------------------------------------------------------------------------
# smolagents *tool* wrappers – every function **must** have Google-style
# docstrings that describe *all* arguments so that smolagents can build a
# JSON schema for tool calls.
# ---------------------------------------------------------------------------


@_make_tool
def list_quarters_for_year_tool(year: int) -> List[int]:
    """Return the list of fiscal quarters that exist for a given year.

    Args:
        year: Calendar year (e.g. ``2009``).

    Returns:
        A list of integers (1–4) representing the quarters that contain data
        for the requested year, sorted in ascending order.
    """
    return list_quarters_for_year(year)


@_make_tool
def get_quarterly_gain_and_loss_days_tool(year: int, quarter: int) -> Tuple[int, int]:
    """Return the pair *(gain_days, loss_days)* for the requested quarter.

    Args:
        year: Calendar year (e.g. ``2009``).
        quarter: Fiscal quarter number (``1``, ``2``, ``3`` or ``4``).

    Returns:
        A tuple ``(gain_days, loss_days)`` with counts of trading days that
        recorded gains vs. losses in the specified quarter.
    """
    return get_quarterly_gain_and_loss_days(year, quarter)


@_make_tool
def get_total_gain_trading_days_for_year_tool(year: int) -> int:
    """Return the *total* number of gain days recorded in the year.

    Args:
        year: Calendar year (e.g. ``2009``).

    Returns:
        The aggregated count of trading days on which gains were recorded
        during the year.
    """
    return get_total_gain_trading_days_for_year(year)


@_make_tool
def get_total_loss_trading_days_for_year_tool(year: int) -> int:
    """Return the *total* number of loss days recorded in the year.

    Args:
        year: Calendar year (e.g. ``2009``).

    Returns:
        The aggregated count of trading days on which losses were recorded
        during the year.
    """
    return get_total_loss_trading_days_for_year(year)


# --------------------------- Distractor tools ------------------------------


@_make_tool
def get_daily_pnl_row_count_tool(year: int, pnl_type: str) -> int:
    """Return how many daily rows exist for *year* / *pnl_type*.

    Args:
        year: Calendar year (e.g. ``2009``).
        pnl_type: Either ``"gain"`` or ``"loss"``.

    Returns:
        The number of rows in the daily P&L table that match the criteria.
    """
    return get_daily_pnl_row_count(year, pnl_type)


@_make_tool
def get_sum_pnl_amount_for_quarter_tool(year: int, quarter: int) -> float:
    """Return the net P&L amount (USD) for the specified quarter.

    This figure is *not* required to answer the main question but provides a
    plausible distraction.

    Args:
        year: Calendar year (e.g. ``2009``).
        quarter: Fiscal quarter number (``1`` – ``4``).

    Returns:
        The net dollar amount (can be positive or negative) recorded in the
        quarter.
    """
    return get_sum_pnl_amount_for_quarter(year, quarter)


# ---------------------------------------------------------------------------
# Build ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a *smolagents* ToolCallingAgent wired to our wrappers.

    Args:
        model_name: Chat-model identifier understood by *smolagents*.
        api_key: Optional API key for the provider.
        api_base: Optional alternative base URL for the provider.

    Returns:
        An initialised ``ToolCallingAgent`` ready to run with a system prompt.
    """

    tool_objects = [
        list_quarters_for_year_tool,
        get_quarterly_gain_and_loss_days_tool,
        get_total_gain_trading_days_for_year_tool,
        get_total_loss_trading_days_for_year_tool,
        get_daily_pnl_row_count_tool,          # red herring
        get_sum_pnl_amount_for_quarter_tool,   # red herring
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=12,
        # The agent returns structured data that we serialise later.
        return_full_result=True,
        verbosity_level=20,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point executed by evaluation harness
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple script
    """Run the agent with the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the market-risk QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's *final* answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning / tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="Provider API key (if needed)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Ensure database exists
    _ensure_db()

    # 2️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 3️⃣  Build and run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    full_result = agent.run(system_prompt)
    final_answer: str = str(full_result.output).strip()

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # smolagents returns pydantic objects which need to be converted to plain dicts
    messages_serialisable = [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in full_result.messages]
    verbose_payload = {
        "messages": messages_serialisable,
        "output": final_answer,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
