import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – expected in evaluation env
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic imported from our *augmented* tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_fiscal_years_with_transactions,
    get_repurchase_transactions,
    calculate_average_price,
    calculate_percentage_change,
    get_program_authorised_amount,  # decoy – not needed for the correct chain
)

###############################################################################
#  Wrap the low-level Python callables with smolagents' `@tool` decorator.    #
###############################################################################


@_make_tool
def list_fiscal_years_with_transactions_tool() -> List[int]:
    """Return every fiscal year that contains at least one share-repurchase
    transaction.

    Returns
    -------
    List[int]
        Sorted list of fiscal-year integers, e.g. ``[2005, 2006, 2007]``.
    """

    return list_fiscal_years_with_transactions()


@_make_tool
def get_repurchase_transactions_tool(year: int) -> List[Dict]:
    """Fetch granular share-repurchase transactions for a single fiscal year.

    Args:
        year (int): Fiscal year for which the detailed transaction rows should
            be returned (e.g. ``2007``).

    Returns:
        List[dict]: Each dictionary contains the keys ``txn_id``, ``program_id``,
        ``shares``, ``cost`` and ``type``.
    """

    return get_repurchase_transactions(year)


@_make_tool
def calculate_average_price_tool(total_cost: float, total_shares: int) -> float:
    """Compute the average price per share (USD).

    Args:
        total_cost (float): Aggregate dollars spent repurchasing shares.
        total_shares (int): Number of shares repurchased corresponding to
            *total_cost*.

    Returns:
        float: Average price per share (``total_cost / total_shares``).
    """

    return calculate_average_price(total_cost, total_shares)


@_make_tool
def calculate_percentage_change_tool(old_price: float, new_price: float) -> float:
    """Compute the percentage change from *old_price* to *new_price*.

    Args:
        old_price (float): Baseline price.
        new_price (float): Subsequent comparison price.

    Returns:
        float: Percentage change expressed as ``(new_price - old_price)/old_price * 100``.
    """

    return calculate_percentage_change(old_price, new_price)


# ---------------------------------------------------------------------------
# Distraction tool – not required for the optimal reasoning chain
# ---------------------------------------------------------------------------


@_make_tool
def get_program_authorised_amount_tool(program_id: int) -> float:
    """Return the board-authorised dollar amount for a repurchase programme.

    Args:
        program_id (int): Identifier of the repurchase programme.

    Returns:
        float: Dollar amount authorised for *program_id*.
    """

    return get_program_authorised_amount(program_id)


###############################################################################
#  Agent factory                                                              #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a ToolCallingAgent wired to the finance tools."""

    tool_objects = [
        list_fiscal_years_with_transactions_tool,
        get_repurchase_transactions_tool,
        calculate_average_price_tool,
        calculate_percentage_change_tool,
        get_program_authorised_amount_tool,  # decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
#  CLI entry-point                                                            #
###############################################################################

def main() -> None:  # noqa: D401 – imperative mood
    """Run the LLM agent on the supplied system prompt and persist its output."""

    parser = argparse.ArgumentParser(description="Execute the share-repurchase QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning/tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Base URL for the LLM provider")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": result.output,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
