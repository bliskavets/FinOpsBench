import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency – *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – smolagents expected in the eval env
    raise ImportError(
        "The 'smolagents' Python package is required but not installed. "
        "Install it via `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_years_in_range,
    get_year_end_balance,
    convert_amount,
    get_conversion_factor,
    is_year_receivable,
    # Distractors – not required for the optimal reasoning path
    get_total_transactions_amount,
    get_random_financial_statement_items,
)

###############################################################################
#                              Tool wrappers                                 #
###############################################################################

@_make_tool
def list_years_in_range_tool(start_year: int, end_year: int) -> List[int]:
    """Return all fiscal years present in the database between *start_year* and *end_year*.

    Args:
        start_year: First year of the inclusive range (e.g., 2008).
        end_year:   Last year of the inclusive range (e.g., 2011).

    Returns:
        A list of integer years sorted in ascending order.
    """
    return list_years_in_range(start_year, end_year)


@_make_tool
def get_year_end_balance_tool(year: int) -> int:
    """Fetch the money-pool year-end balance for *year* (in THOUSANDS of USD).

    Args:
        year: Fiscal year whose balance you want (e.g., 2010).

    Returns:
        The raw balance in **thousands** of dollars.  Positive ⇒ receivable; negative ⇒ payable.
    """
    return get_year_end_balance(year)


@_make_tool
def convert_amount_tool(amount: float, from_unit: str, to_unit: str) -> float:
    """Convert a monetary *amount* between two units using the stored conversion factors.

    Args:
        amount:     Numeric amount to convert.
        from_unit:  Source unit – one of "thousand", "million", or "billion".
        to_unit:    Target unit – one of "thousand", "million", or "billion".

    Returns:
        The converted amount expressed in *to_unit*.
    """
    return convert_amount(amount, from_unit, to_unit)


@_make_tool
def get_conversion_factor_tool(from_unit: str, to_unit: str) -> float:
    """Return the multiplicative factor that converts *from_unit* → *to_unit*.

    Args:
        from_unit: Source monetary unit.
        to_unit:   Target monetary unit.

    Returns:
        The numeric factor so that `amount_in_to_unit = amount_in_from_unit × factor`.
    """
    return get_conversion_factor(from_unit, to_unit)


@_make_tool
def is_year_receivable_tool(year: int) -> bool:
    """Tell whether the specified fiscal *year* ended with a receivable.

    Args:
        year: Fiscal year to inspect.

    Returns:
        True if the stored balance is ≥0, else False.
    """
    return is_year_receivable(year)

###############################################################################
#                  Distractor / non-essential tool wrappers                  #
###############################################################################

@_make_tool
def get_total_transactions_amount_tool(year: int) -> int:
    """Return the **net** total of all money-pool transactions for *year* (noise).

    Args:
        year: Fiscal year.

    Returns:
        Net transactional amount in thousands of USD (may be positive or negative).
    """
    return get_total_transactions_amount(year)


@_make_tool
def get_random_financial_statement_items_tool(year: int, limit: int = 5) -> List[Tuple[str, float]]:
    """Return a random sample of miscellaneous financial-statement items (distractor).

    Args:
        year:  Fiscal year whose items to sample.
        limit: Maximum number of rows to return.

    Returns:
        A list of tuples `(item_name, amount)`.
    """
    return get_random_financial_statement_items(year, limit)

###############################################################################
#                              Agent factory                                 #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct a *ToolCallingAgent* wired to every wrapper defined above.

    Args:
        model_name: OpenAI chat-model identifier.
        api_key:    Optional API key (reads from env if omitted).
        api_base:   Custom API base URL (rarely needed).

    Returns:
        An initialised `ToolCallingAgent` instance ready for `.run()`.
    """

    all_tools = [
        list_years_in_range_tool,
        get_year_end_balance_tool,
        convert_amount_tool,
        get_conversion_factor_tool,
        is_year_receivable_tool,
        # Distractors
        get_total_transactions_amount_tool,
        get_random_financial_statement_items_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=all_tools,
        model=model,
        max_steps=12,
        verbosity_level=20,  # emit chain-of-thought & tool calls for debugging
        return_full_result=True,
    )

###############################################################################
#                                   CLI                                      #
###############################################################################

def main() -> None:  # noqa: D401
    """Entry-point: run the agent on the given system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional)")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Load system prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # 2️⃣  Build & execute agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    final_answer = run_result.output.strip()

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    # Store a JSON-serialisable verbose log
    verbose_payload = {
        "final_answer": final_answer,
        "messages": [str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
