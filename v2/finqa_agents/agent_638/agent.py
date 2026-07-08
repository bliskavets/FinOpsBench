import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents import Tool, ToolCallingAgent  # type: ignore
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from the *augmented* toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_instruments,
    search_instrument_names,
    get_amount_for_instrument_year,
    sum_category_payments,
    get_fx_rate,
    compute_ratio,
)

###############################################################################
# Tool wrappers exposed to the language-model agent                           #
###############################################################################


@_make_tool
def list_all_instruments_tool() -> List[str]:
    """Return the names of every instrument present in the database."""

    return list_all_instruments()


@_make_tool
def search_instrument_names_tool(keyword: str) -> List[str]:
    """Search instrument names that *contain* ``keyword`` (case-insensitive).

    Args:
        keyword (str): Sub-string to match inside instrument names.

    Returns:
        list[str]: Alphabetically sorted list of matching names.
    """

    return search_instrument_names(keyword)


@_make_tool
def get_amount_for_instrument_year_tool(instrument_name: str, fiscal_year: int) -> float:
    """Look up the payment amount for a single instrument and year.

    Args:
        instrument_name (str): Exact instrument name to retrieve (case-insensitive).
        fiscal_year (int): Four-digit fiscal year, e.g. ``2006``.

    Returns:
        float: Amount due (in millions of the stored currency, typically USD).
    """

    return get_amount_for_instrument_year(instrument_name, fiscal_year)


@_make_tool
def sum_category_payments_tool(category: str, fiscal_year: int) -> float:
    """Sum payments for all instruments in a category and fiscal year.

    Args:
        category (str): Category label, e.g. ``"long-term debt"``.
        fiscal_year (int): Four-digit fiscal year.

    Returns:
        float: Sum in millions of USD (rows in other currencies are skipped).
    """

    return sum_category_payments(category, fiscal_year)


@_make_tool
def get_fx_rate_tool(date_iso: str, from_ccy: str, to_ccy: str) -> float:
    """Retrieve the FX rate for a given currency pair on a specific date.

    Args:
        date_iso (str): Date in ``YYYY-MM-DD`` format.
        from_ccy (str): ISO 3-letter source currency code.
        to_ccy (str): ISO 3-letter target currency code.

    Returns:
        float: FX rate (units of *to_ccy* per one *from_ccy*).
    """

    return get_fx_rate(date_iso, from_ccy, to_ccy)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float, digits: int = 2) -> float:
    """Divide ``numerator`` by ``denominator`` and round the result.

    Args:
        numerator (float): Value to be divided.
        denominator (float): Value to divide by. **Must not be zero.**
        digits (int, optional): Decimal places to round to (default ``2``).

    Returns:
        float: Rounded ratio.
    """

    return compute_ratio(numerator, denominator, digits)


###############################################################################
# Agent factory                                                               #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ``ToolCallingAgent`` wired to the wrapped tools."""

    tool_objs: List[Tool] = [
        list_all_instruments_tool,
        search_instrument_names_tool,
        get_amount_for_instrument_year_tool,
        sum_category_payments_tool,
        get_fx_rate_tool,
        compute_ratio_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
# Command-line interface                                                      #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent on the provided system prompt and save its answer."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required by the backend)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt -------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent ----------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs ----------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m)  # type: ignore
            for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
