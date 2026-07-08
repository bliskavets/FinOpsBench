import argparse
import json
from pathlib import Path
from typing import Optional, Tuple

# ---------------------------------------------------------------------------
# Required external dependency – expected to be present in the evaluation
# container.  We fail loudly with a helpful message if it is missing.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it via `pip install smolagents` before running agent.py."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_quarter_date_range,
    sum_repurchase_shares_in_date_range,
    sum_repurchase_cost_in_date_range,
    compute_average_price_per_share,
    get_legacy_average_price,
    get_program_authorization_amount,
)

###############################################################################
# Wrapper functions turned into *tools* for smolagents.  THE **ONLY** CHANGE  #
# COMPARED WITH THE PREVIOUS VERSION IS THAT **ALL** ARGUMENTS ARE NOW         #
# EXPLICITLY DOCUMENTED IN THE DOCSTRINGS SO THAT smolagents CAN PARSE THEM.  #
###############################################################################

@make_tool
def get_quarter_date_range_tool(year: int, quarter: str) -> Tuple[str, str]:
    """Return the first and last calendar date for the specified fiscal quarter.

    Args:
        year: Four-digit calendar year, e.g. ``2008``.
        quarter: Fiscal-quarter label – one of ``"Q1"``, ``"Q2"``, ``"Q3"`` or ``"Q4"``.

    Returns:
        A tuple ``(start_date, end_date)`` where each element is an ISO-8601
        string in the form ``YYYY-MM-DD``.
    """
    return get_quarter_date_range(year, quarter)


@make_tool
def sum_repurchase_shares_in_date_range_tool(start_date: str, end_date: str) -> int:
    """Sum the number of shares repurchased between two dates (inclusive).

    Args:
        start_date: Inclusive start date in ISO-8601 format ``YYYY-MM-DD``.
        end_date: Inclusive end date in ISO-8601 format ``YYYY-MM-DD``.

    Returns:
        The total number of shares repurchased (absolute count, *not* in
        millions) as an integer.
    """
    return sum_repurchase_shares_in_date_range(start_date, end_date)


@make_tool
def sum_repurchase_cost_in_date_range_tool(start_date: str, end_date: str) -> float:
    """Sum the total USD cost of repurchases executed between two dates.

    Args:
        start_date: Inclusive start date in ISO-8601 format ``YYYY-MM-DD``.
        end_date: Inclusive end date in ISO-8601 format ``YYYY-MM-DD``.

    Returns:
        Aggregate cost (absolute USD, *not* in millions) as a float.
    """
    return sum_repurchase_cost_in_date_range(start_date, end_date)


@make_tool
def compute_average_price_per_share_tool(total_shares: int, total_cost: float) -> float:
    """Compute the average price paid per share.

    Args:
        total_shares: Absolute number of shares purchased.
        total_cost: Aggregate USD cost corresponding to ``total_shares``.

    Returns:
        Average price per share, rounded to two decimal places.
    """
    return compute_average_price_per_share(total_shares, total_cost)


# ---------------------------------------------------------------------------
# Additional (potentially misleading) helpers – still exposed to the agent.
# ---------------------------------------------------------------------------
@make_tool
def get_legacy_average_price_tool(year: int, quarter: str) -> float:
    """Retrieve the *legacy* average price from a deprecated aggregated table.

    Args:
        year: Four-digit calendar year.
        quarter: Fiscal-quarter label – one of ``"Q1"``, ``"Q2"``, ``"Q3"`` or ``"Q4"``.

    Returns:
        Average price per share from the legacy table (may be inaccurate).
    """
    return get_legacy_average_price(year, quarter)


@make_tool
def get_program_authorization_amount_tool(program_id: int) -> float:
    """Return the authorised dollar amount for a repurchase programme.

    Args:
        program_id: Integer identifier of the stock-repurchase programme.

    Returns:
        Authorised amount (in millions of USD) for the specified programme.
    """
    return get_program_authorization_amount(program_id)


# ---------------------------------------------------------------------------
# Helper to build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a smolagents.ToolCallingAgent wired to our tools."""

    tools = [
        get_quarter_date_range_tool,
        sum_repurchase_shares_in_date_range_tool,
        sum_repurchase_cost_in_date_range_tool,
        compute_average_price_per_share_tool,
        get_legacy_average_price_tool,
        get_program_authorization_amount_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,  # optimal plan needs ~4 steps – leave headroom
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# Command-line interface
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool usage.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's full reasoning & tool-call log will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)
    final_answer = str(run_result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in run_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
