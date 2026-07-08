import argparse
import json
from pathlib import Path
from typing import Any, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Third-party dependency supplied by the evaluation harness
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – installed in the eval image
    raise ImportError(
        "The 'smolagents' package is required to run the agent.\n"
        "Install it with `pip install smolagents` before execution."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic (lives in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies as _list_companies,
    get_balance_sheet_value as _get_balance_sheet_value,
    get_exchange_rate as _get_exchange_rate,
    convert_to_usd as _convert_to_usd,
    calculate_percentage_change as _calculate_percentage_change,
    get_average_liabilities as _get_average_liabilities,  # intentional decoy
)

###############################################################################
# Tool wrappers – each exposes a function with a fully-described docstring     #
###############################################################################


@_tool
def list_companies() -> List[str]:  # type: ignore[override]
    """Return the list of all company names stored in the synthetic database.

    Returns:
        list[str]: Distinct company names (case preserved).
    """

    return _list_companies()


@_tool
def get_balance_sheet_value(company: str, year: int, line_item: str) -> Tuple[float, str]:  # type: ignore[override]
    """Retrieve a raw balance-sheet amount for a given company / year / item.

    Args:
        company (str): Exact company name (case-insensitive), e.g. "Snap-on".
        year (int): Fiscal year of interest (e.g. 2007).
        line_item (str): Balance-sheet line item, such as "total current liabilities".

    Returns:
        Tuple[float, str]: The amount (in millions) and its three-letter ISO currency code.
    """

    return _get_balance_sheet_value(company, year, line_item)


@_tool
def get_exchange_rate(currency: str, year: int) -> float:  # type: ignore[override]
    """Return the currency-to-USD exchange rate for a specific fiscal year.

    Args:
        currency (str): Three-letter ISO currency code (e.g. "EUR").
        year (int): Fiscal year for which the FX rate is required (e.g. 2007).

    Returns:
        float: Conversion factor such that *foreign_amount × rate = USD amount*.
    """

    return _get_exchange_rate(currency, year)


@_tool
def convert_to_usd(amount: float, exchange_rate: float) -> float:  # type: ignore[override]
    """Convert a monetary figure expressed in a foreign currency into USD.

    Args:
        amount (float): Amount expressed in the source currency (millions).
        exchange_rate (float): FX rate obtained via ``get_exchange_rate``.

    Returns:
        float: Equivalent amount in USD (millions), rounded to four decimals.
    """

    return _convert_to_usd(amount, exchange_rate)


@_tool
def calculate_percentage_change(new_value: float, old_value: float) -> float:  # type: ignore[override]
    """Calculate the percentage change between two values.

    Args:
        new_value (float): The newer or current figure.
        old_value (float): The baseline or prior-year figure.

    Returns:
        float: Percentage change rounded to one decimal place.  A negative
               result denotes a decrease, a positive result an increase.
    """

    return _calculate_percentage_change(new_value, old_value)


# This decoy tool is kept to preserve the original distraction intent
@_tool
def get_average_liabilities(company: str) -> float:  # type: ignore[override]
    """Return the *average* of a company’s total current liabilities.

    Args:
        company (str): Exact company name (case-insensitive).

    Returns:
        float: Average of the company’s total current liabilities across all years.
    """

    return _get_average_liabilities(company)

###############################################################################
# Helper – build the ToolCallingAgent                                         #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to the financial-analysis toolkit."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tools = [
        list_companies,
        get_balance_sheet_value,
        get_exchange_rate,
        convert_to_usd,
        calculate_percentage_change,
        get_average_liabilities,  # deliberate distraction
    ]

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )

###############################################################################
# Utility – serialise messages into JSON-friendly structures                  #
###############################################################################

def _serialise_messages(msgs: List[Any]) -> List[Any]:
    """Convert smolagents message objects into JSON-serialisable data.

    The implementation is intentionally simple: each message is stringified.
    This guarantees that *any* object – including ones that embed complex
    Python types – can be serialised by `json.dumps`.
    """

    return [str(m) for m in msgs]

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:  # noqa: D401 – simple runner
    """Run the LLM agent and store both the answer and verbose trace."""

    parser = argparse.ArgumentParser(description="Execute the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Base URL for the model provider")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    verbose_payload = {
        "final_answer": final_answer,
        "messages": _serialise_messages(agent_result.messages),  # type: ignore[attr-defined]
    }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
