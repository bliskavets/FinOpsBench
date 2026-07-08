import argparse
import json
from pathlib import Path
from typing import List, Optional, Union

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents import ToolCallingAgent    # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – evaluated environment expected to have it
    raise ImportError(
        "The 'smolagents' Python package is required. Install it with:\n   pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific implementations that actually talk to the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_statements as _list_statements_impl,
    list_line_items as _list_line_items_impl,
    get_amount as _get_amount_impl,
    calculate_percentage as _calculate_percentage_impl,
    list_recurring_operating_expenses as _list_recurring_operating_expenses_impl,
    get_random_financial_quote as _get_random_financial_quote_impl,
)

###############################################################################
#                                TOOL WRAPPERS                                #
###############################################################################
# IMPORTANT:  All arguments **must** be documented in the docstring so that
# smolagents can derive an OpenAI-compatible JSON schema.  Missing descriptions
# will raise a DocstringParsingException at runtime (which is exactly what we
# just saw for `list_recurring_operating_expenses`).
###############################################################################

@_make_tool
def list_statements() -> List[str]:
    """Return the names of all financial statements that exist in the database."""
    return _list_statements_impl()


@_make_tool
def list_line_items(statement_name: str, recurring_only: Optional[bool] = None) -> List[str]:
    """Return line-item names that appear inside *statement_name*.

    Args:
        statement_name: The exact name of the statement as returned by
            ``list_statements()`` (case sensitive).
        recurring_only: Set to **True** to show only *recurring* items, **False**
            for *non-recurring* items, or **None** (default) to list *both* kinds.
    """
    return _list_line_items_impl(statement_name, recurring_only)


@_make_tool
def get_amount(
    year: int,
    statement_name: str,
    line_item_name: str,
    recurring: Optional[bool] = None,
) -> Optional[Union[int, float]]:
    """Return the absolute amount (in millions USD) for the given triple.

    Args:
        year: Fiscal year (e.g. ``2008``).
        statement_name: One of the values from :pyfunc:`list_statements`.
        line_item_name: One of the items returned by :pyfunc:`list_line_items`.
        recurring: If **True**, look at *recurring* data only; if **False** look
            at *non-recurring* data only; if **None** (default) prefer the
            non-recurring number but fall back to recurring if necessary.

    Returns:
        The requested amount (``int`` / ``float``) **or** *None* if not found.
    """
    return _get_amount_impl(year, statement_name, line_item_name, recurring=recurring)


@_make_tool
def calculate_percentage(numerator: float, denominator: float, decimals: int = 2) -> str:
    """Compute ``numerator / denominator`` as a percentage string rounded *up*.

    Args:
        numerator: Numerator of the fraction.
        denominator: Denominator of the fraction.
        decimals: Number of decimal places (default **2**).
    """
    return _calculate_percentage_impl(numerator, denominator, decimals=decimals)


# ---------------------------   Optional / decoy   ---------------------------

@_make_tool
def list_recurring_operating_expenses(year: int) -> List[str]:
    """Return recurring operating-expense type line-items for *year*.

    Args:
        year: Fiscal year for which to list recurring operating expenses.

    Returns:
        A sorted list of line-item names that represent recurring operating
        expenses recorded in the specified fiscal year.
    """
    return _list_recurring_operating_expenses_impl(year)


@_make_tool
def get_random_financial_quote() -> str:
    """Return a random motivational finance quote.  Purely cosmetic."""
    return _get_random_financial_quote_impl()


###############################################################################
#                              AGENT FACTORY                                  #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a *smolagents* ToolCallingAgent wired to **all** available tools."""

    tools = [
        list_statements,
        list_line_items,
        get_amount,
        calculate_percentage,
        list_recurring_operating_expenses,
        get_random_financial_quote,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
#                                   CLI                                       #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent on the provided prompt and persist both short & verbose output."""

    parser = argparse.ArgumentParser(description="Execute the tool-calling financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model ID")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="OpenAI Base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's concise answer will be stored")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing full agent output & reasoning")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)  # smolagents returns a ToolCallingAgentResult

    answer_str = str(run_result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(answer_str, encoding="utf-8")

    # Persist the *entire* conversation incl. tool calls for debugging purposes
    verbose_payload = {
        "output": answer_str,
        # `run_result.messages` is not JSON-serialisable by default, so we cast
        # each message to ``str`` (adequate for debugging / evaluation purposes).
        "messages": [str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()