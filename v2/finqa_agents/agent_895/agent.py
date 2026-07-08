import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as e:  # pragma: no cover – the evaluation environment provides it
    raise ImportError(
        "The 'smolagents' Python package is required to run the agent. "
        "Install it via `pip install smolagents`."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific helper functions – imported from our augmented tool suite
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_repurchase_period_ids_overlapping_month,
    get_repurchase_summary,
    calculate_value_in_millions,
    aggregate_monthly_repurchase_value,
    get_closing_price,
    list_treasury_transactions,
)

###############################################################################
# 1️⃣  Wrap every underlying Python helper with a *smolagents* Tool object
###############################################################################

@_make_tool
def find_repurchase_period_ids_overlapping_month_tool(year: int, month: int) -> List[int]:
    """Return IDs of share-repurchase periods that overlap a calendar month.

    Args:
        year: Four-digit calendar year (e.g. ``2012``).
        month: Calendar month in the range 1-12 (e.g. ``12`` for December).

    Returns:
        A list of integer *period IDs* that have any overlap with the given
        month.  The IDs can subsequently be passed to
        ``get_repurchase_summary_tool`` to retrieve the numeric disclosure for
        each period.
    """
    return find_repurchase_period_ids_overlapping_month(year, month)


@_make_tool
def get_repurchase_summary_tool(period_id: int) -> Dict[str, Any]:
    """Fetch the disclosure metrics for a single share-repurchase period.

    Args:
        period_id: Numeric identifier of the repurchase period obtained from
            ``find_repurchase_period_ids_overlapping_month_tool``.

    Returns:
        A dictionary containing (at minimum) these keys::

            {
              'shares_purchased': int,
              'average_price_per_share': float,
              'shares_purchased_program': int,
              'amount_available_millions': float,
            }
    """
    return get_repurchase_summary(period_id)


@_make_tool
def calculate_value_in_millions_tool(shares: int, average_price_per_share: float, rounding: int = 2) -> float:
    """Convert *shares × price* into a dollar value expressed in millions.

    Args:
        shares: Number of shares purchased.
        average_price_per_share: Average dollar price paid per share.
        rounding: Decimal places to round the result to (default ``2``).

    Returns:
        Total cost of the repurchase block, in millions of USD, rounded to the
        requested precision.
    """
    return calculate_value_in_millions(shares, average_price_per_share, rounding=rounding)


@_make_tool
def aggregate_monthly_repurchase_value_tool(year: int, month: int, rounding: int = 1) -> float:
    """Convenience helper that returns the *combined* repurchase value.

    Args:
        year: Four-digit year.
        month: Calendar month (1-12).
        rounding: Decimal places for the final result (default ``1``).

    Returns:
        The total dollar value (in millions) of **all** repurchase activity
        that occurred during the specified month.
    """
    return aggregate_monthly_repurchase_value(year, month, rounding=rounding)


# -------------------------------  Decoy tools  ------------------------------

@_make_tool
def get_closing_price_tool(trade_date: str) -> Optional[float]:
    """Look up the market closing price of the stock on a given date.

    Args:
        trade_date: ISO-formatted date string (YYYY-MM-DD).

    Returns:
        The closing price on that date, or ``None`` if no data are available.
        This information is *not* required to answer the main question – it is
        included as a distractor.
    """
    return get_closing_price(trade_date)


@_make_tool
def list_treasury_transactions_tool(start_date: str, end_date: str) -> List[Dict[str, Any]]:
    """List treasury-share movements between two dates (inclusive).

    Args:
        start_date: ISO date string marking the beginning of the range.
        end_date: ISO date string marking the end of the range.

    Returns:
        A list of dictionaries, each describing a treasury-share issuance or
        repurchase.  This tool is a decoy and is unnecessary for the optimal
        solution path.
    """
    return list_treasury_transactions(start_date, end_date)

###############################################################################
# 2️⃣  Helper – build a ToolCallingAgent wired up to our wrapped tools
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a *smolagents* ToolCallingAgent instance.

    Args:
        model_name: Name / ID of the chat model to use (e.g. ``gpt-3.5-turbo-0613``).
        api_key: API key for the model provider (OpenAI key, etc.).
        api_base: Optional custom API base URL.

    Returns:
        An instantiated ``ToolCallingAgent`` ready to ``run(system_prompt)``.
    """
    tool_objs: List[Tool] = [
        find_repurchase_period_ids_overlapping_month_tool,
        get_repurchase_summary_tool,
        calculate_value_in_millions_tool,
        aggregate_monthly_repurchase_value_tool,
        get_closing_price_tool,          # decoy
        list_treasury_transactions_tool, # decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=8,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# 3️⃣  CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401 – simple script
    """Run the LLM-powered agent and save its answer & reasoning trace."""

    parser = argparse.ArgumentParser(description="Run the smolagents finance QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env var may also be used)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (for Azure / local gateways)")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ---------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # ---------------------------------------------------------------------
    # 2️⃣  Build agent & obtain answer
    # ---------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output if hasattr(result, "output") else str(result)

    # ---------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer.strip())

    verbose_payload = {
        "answer": final_answer.strip(),
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in getattr(result, "messages", [])],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
