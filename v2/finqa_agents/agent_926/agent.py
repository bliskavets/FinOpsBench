import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import tool, ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
except ImportError as exc:  # pragma: no cover – evaluation infra installs it
    raise ImportError(
        "The 'smolagents' package is required for the agent to run. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific primitives (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_company_names as _list_all_company_names,
    list_all_acquisitions as _list_all_acquisitions,
    get_acquisition_id_from_target as _get_acquisition_id_from_target,
    list_all_allocation_items as _list_all_allocation_items,
    get_purchase_price_item_amount as _get_purchase_price_item_amount,
    get_total_purchase_price_local as _get_total_purchase_price_local,
    get_acquisition_currency as _get_acquisition_currency,
    get_total_purchase_price_usd as _get_total_purchase_price_usd,
    calculate_percentage as _calculate_percentage,
    get_fx_rate_for_date as _get_fx_rate_for_date,
)

###############################################################################
# Helper – wrap each function with @tool and add fully-described docstrings.  #
###############################################################################

@tool
def list_all_company_names() -> List[str]:
    """Return the legal names of every company stored in the database.

    Returns:
        A list containing the company names sorted alphabetically.
    """
    return _list_all_company_names()


@tool
def list_all_acquisitions() -> List[str]:
    """Return human-readable strings describing every acquisition.

    Each string is of the form "Acquirer → Target".

    Returns:
        A list with one description string per acquisition.
    """
    return _list_all_acquisitions()


@tool
def get_acquisition_id_from_target(target_company_name: str) -> Optional[int]:
    """Resolve the internal acquisition identifier for a target company.

    Args:
        target_company_name: The full legal name of the company that was
            acquired (the *target* of the transaction).

    Returns:
        The integer `acquisitions.id` value if found, otherwise `None`.
    """
    return _get_acquisition_id_from_target(target_company_name)


@tool
def list_all_allocation_items(acquisition_id: int) -> List[str]:
    """List every purchase-price allocation item recorded for a deal.

    Args:
        acquisition_id: Internal identifier of the acquisition (primary key of
            the `acquisitions` table).

    Returns:
        A list of item names (strings) that appear in the allocation schedule
        for the specified acquisition.
    """
    return _list_all_allocation_items(acquisition_id)


@tool
def get_purchase_price_item_amount(acquisition_id: int, item_name: str) -> Optional[float]:
    """Fetch the amount assigned to a specific allocation line.

    Args:
        acquisition_id: Internal id of the acquisition.
        item_name: Exact name of the allocation line (case-insensitive).

    Returns:
        The numeric amount (in millions of local currency) or `None` if the
        item does not exist for the chosen acquisition.
    """
    return _get_purchase_price_item_amount(acquisition_id, item_name)


@tool
def get_total_purchase_price_local(acquisition_id: int) -> Optional[float]:
    """Return the total purchase price expressed in the deal’s original currency.

    Args:
        acquisition_id: Internal acquisition identifier.

    Returns:
        The total purchase price in millions of *local* currency, or `None` if
        the id is invalid.
    """
    return _get_total_purchase_price_local(acquisition_id)


@tool
def get_acquisition_currency(acquisition_id: int) -> Optional[str]:
    """Return the ISO currency code for the specified acquisition.

    Args:
        acquisition_id: Internal identifier of the acquisition.

    Returns:
        Currency code (e.g., "USD", "EUR") or `None` if the id is invalid.
    """
    return _get_acquisition_currency(acquisition_id)


@tool
def get_total_purchase_price_usd(acquisition_id: int) -> Optional[float]:
    """Return the total purchase price converted to USD.

    Args:
        acquisition_id: Internal acquisition identifier.

    Returns:
        The purchase price in millions of USD (conversion performed using the
        stored FX rates) or `None` if data is missing.
    """
    return _get_total_purchase_price_usd(acquisition_id)


@tool
def calculate_percentage(part: float, whole: float, decimals: int = 1) -> str:
    """Format a ratio as a percentage string.

    Args:
        part: Numerator of the ratio.
        whole: Denominator of the ratio.
        decimals: Number of digits after the decimal point (default = 1).

    Returns:
        Formatted string representation, e.g., "82.8%".
    """
    return _calculate_percentage(part, whole, decimals)


@tool
def get_fx_rate_for_date(fx_date: str, currency: str) -> Optional[float]:
    """Fetch the stored FX rate (currency → USD) for a given date.

    Args:
        fx_date: Calendar date in ISO format (YYYY-MM-DD).
        currency: ISO currency code (e.g., "EUR").

    Returns:
        The USD conversion rate or `None` if no rate is stored for that pair.
    """
    return _get_fx_rate_for_date(fx_date, currency)


TOOLS = [
    list_all_company_names,
    list_all_acquisitions,
    get_acquisition_id_from_target,
    list_all_allocation_items,
    get_purchase_price_item_amount,
    get_total_purchase_price_local,
    get_acquisition_currency,
    get_total_purchase_price_usd,
    calculate_percentage,
    get_fx_rate_for_date,
]


# ---------------------------------------------------------------------------
# Agent constructor
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to our finance-specific tools.

    Args:
        model_name: Identifier for the chat model (e.g., "gpt-3.5-turbo-0613").
        api_key:    API key for the chosen model provider (OpenAI-compatible).
        api_base:   Optional alternative API endpoint base URL.

    Returns:
        A ready-to-run ToolCallingAgent instance.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,
        verbosity_level=0,  # stdout kept minimal; full trace stored separately
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the LLM agent and save its answer & reasoning trace to disk."""

    parser = argparse.ArgumentParser(description="Execute the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with verbose trace & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use")
    parser.add_argument("--api_key", default=None, help="OpenAI-compatible API key")
    parser.add_argument("--api_base", default=None, help="Optional alternative API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent and run conversation
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Save full trace (tool-call history & messages) for debugging purposes
    verbose_payload = {
        "answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
