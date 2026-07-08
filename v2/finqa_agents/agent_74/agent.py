import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific primitive functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    get_quarterly_money_pool_amount,
    get_total_money_pool_amount_for_year,
    compute_percent_change,
    get_cash_flow_transactions,
    sum_cash_flow_for_year,
)

# ---------------------------------------------------------------------------
# Wrap primitives as smolagents Tool objects – **docstrings must describe all
# parameters** so that smolagents can generate a JSON schema.
# ---------------------------------------------------------------------------


@make_tool
def list_available_years_tool() -> List[int]:
    """Return the list of fiscal years for which money-pool data exist.

    Returns:
        A list of 4-digit fiscal years ordered ascendingly.
    """

    return list_available_years()


@make_tool
def get_quarterly_money_pool_amount_tool(year: int, quarter: int) -> float:
    """Retrieve the receivable/(payable) amount for *one* quarter.

    Args:
        year: Fiscal year (e.g., ``2002``).
        quarter: Quarter number (``1`` – ``4``).

    Returns:
        The signed amount in *thousands* of U.S. dollars.  Positive means a
        receivable, negative a payable.
    """

    return get_quarterly_money_pool_amount(year, quarter)


@make_tool
def get_total_money_pool_amount_for_year_tool(year: int) -> float:
    """Return the annual receivable/(payable) amount for a fiscal year.

    Args:
        year: Fiscal year (e.g., ``2002``).

    Returns:
        The signed *annual* amount (thousands USD).
    """

    return get_total_money_pool_amount_for_year(year)


@make_tool
def compute_percent_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage change between two values.

    Args:
        old_value: The *baseline* value.
        new_value: The *new* (comparison) value.

    Returns:
        ``((new_value - old_value) / |old_value|) * 100``.  If ``old_value`` is
        0 the function returns positive infinity.
    """

    return compute_percent_change(old_value, new_value)


# ---------------------------------------------------------------------------
# Distraction / noise tools – not required for the optimal path
# ---------------------------------------------------------------------------


@make_tool
def get_cash_flow_transactions_tool(start_date: str, end_date: str, limit: int = 20) -> List[Tuple[str, float, str]]:
    """Return example cash-flow transactions in a date range (decoy).

    Args:
        start_date: Inclusive start date in ISO format (YYYY-MM-DD).
        end_date: Inclusive end date in ISO format (YYYY-MM-DD).
        limit: Maximum number of transactions to return (default ``20``).

    Returns:
        A list of tuples ``(tx_date, amount, description)``.
    """

    return get_cash_flow_transactions(start_date, end_date, limit)


@make_tool
def sum_cash_flow_for_year_tool(year: int) -> float:
    """Sum all cash-flow transactions recorded in a calendar year (decoy).

    Args:
        year: Calendar year, e.g., ``2004``.

    Returns:
        Net cash-flow amount for the year (USD).
    """

    return sum_cash_flow_for_year(year)


# ---------------------------------------------------------------------------
# Build the ToolCallingAgent wired to our tools
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Factory that wires all tools to a smolagents.ToolCallingAgent."""

    tools = [
        list_available_years_tool,
        get_quarterly_money_pool_amount_tool,
        get_total_money_pool_amount_for_year_tool,
        compute_percent_change_tool,
        get_cash_flow_transactions_tool,  # noise
        sum_cash_flow_for_year_tool,       # noise
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,  # ensure messages capture tool calls
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Money-Pool QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer (plain text).")
    parser.add_argument("--output_verbose", required=True, help="Where to write verbose JSON with reasoning & tool calls.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model to use (passed to smolagents OpenAIModel).")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model provider.")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the API endpoint.")
    args = parser.parse_args()

    # Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # Build and run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()