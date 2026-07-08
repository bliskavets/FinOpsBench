import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# External dependency – smolagents ------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run this script. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Pydantic model used for structured I/O ------------------------------------
# ---------------------------------------------------------------------------
from pydantic import BaseModel, Field  # type: ignore – present in runtime


class Transaction(BaseModel):
    """Dataclass representing one quarterly third-party-sales transaction.

    Attributes
    ----------
    quarter : int
        Fiscal quarter number (1–4).
    currency : str
        ISO–4217 currency code (e.g. "USD" or "EUR").
    amount : float
        Amount recorded *in the original currency*.
    """

    quarter: int = Field(..., description="Fiscal quarter number (1–4)")
    currency: str = Field(..., description="ISO currency code, e.g. 'USD'")
    amount: float = Field(..., description="Amount expressed in the original currency")


# ---------------------------------------------------------------------------
# Domain-specific helper functions implemented in *tools_augmented.py* -------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_segments,
    get_segment_id,
    get_narrative_growth_percent,
    get_supported_currencies,
    get_usd_conversion_rate,
    get_sales_transactions,
    sum_transactions_usd,
)

###############################################################################
# Tool wrappers – exposed to the LLM via the @_tool decorator                 #
###############################################################################


@_tool
def list_available_segments_tool() -> List[str]:
    """Return all business-segment names stored in the internal database.

    Returns
    -------
    List[str]
        Alphabetically-sorted list of segment names.
    """

    return list_available_segments()


@_tool
def get_segment_id_tool(segment_name: str) -> Optional[int]:
    """Translate a human-readable segment name into its numeric identifier.

    Args:
        segment_name: Exact segment name (case sensitive) as returned by
            ``list_available_segments_tool``.

    Returns:
        The integer identifier used inside the database, or ``None`` if the
        segment does not exist.
    """

    return get_segment_id(segment_name)


@_tool
def get_narrative_growth_percent_tool(segment_name: str, start_year: int, end_year: int) -> Optional[float]:
    """Return the growth percentage explicitly disclosed in the narrative.

    Args:
        segment_name: Business-segment name.
        start_year: Fiscal year that serves as the base for the comparison.
        end_year: Fiscal year being compared against *start_year*.

    Returns:
        The growth percentage (for example ``7.0`` for **+7 %**) if available;
        otherwise ``None``.
    """

    return get_narrative_growth_percent(segment_name, start_year, end_year)


@_tool
def get_supported_currencies_tool() -> List[str]:
    """List all currency codes present in the database.

    Returns:
        A list of ISO currency codes, e.g. ``["EUR", "USD"]``.
    """

    return get_supported_currencies()


@_tool
def get_usd_conversion_rate_tool(currency_code: str, year: int) -> Optional[float]:
    """Return the average USD–per-unit FX rate for a currency and year.

    Args:
        currency_code: ISO currency code, for example ``"EUR"``.
        year: Fiscal year whose average rate is requested.

    Returns:
        USD value of one currency unit for the supplied year, or ``None`` if
        the rate is unavailable.
    """

    return get_usd_conversion_rate(currency_code, year)


@_tool
def get_sales_transactions_tool(segment_name: str, year: int) -> List[Transaction]:
    """Return quarterly third-party-sales transactions for a segment & year.

    Args:
        segment_name: Business-segment name.
        year: Fiscal year whose transactions should be retrieved.

    Returns:
        A list of :class:`Transaction` objects.  Each contains the quarter
        number, currency code and amount.
    """

    rows = get_sales_transactions(segment_name, year)
    return [Transaction(quarter=q, currency=cur, amount=amt) for (q, cur, amt) in rows]


@_tool
def sum_transactions_usd_tool(transactions: List[Transaction], year: int) -> float:
    """Convert a list of transactions into a single USD total.

    Args:
        transactions: List of :class:`Transaction` objects to be converted and
            summed.
        year: Fiscal year whose FX rates should be used for the conversion.

    Returns:
        Dollar value (rounded to two decimals) of *transactions* expressed in
        USD.
    """

    tuples: List[Tuple[int, str, float]] = [
        (t.quarter, t.currency, t.amount) for t in transactions
    ]
    return sum_transactions_usd(tuples, year)


###############################################################################
# Agent factory                                                               #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and configure a ``ToolCallingAgent`` wired to our toolset.

    Args:
        model_name: OpenAI chat-model identifier (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key: OpenAI API key (``None`` if the environment variable should be used).
        api_base: Alternative base URL compatible with the OpenAI API.

    Returns:
        A ready-to-run :class:`ToolCallingAgent` instance.
    """

    tools = [
        list_available_segments_tool,
        get_segment_id_tool,
        get_narrative_growth_percent_tool,
        get_supported_currencies_tool,
        get_usd_conversion_rate_tool,
        get_sales_transactions_tool,
        sum_transactions_usd_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=llm,
        max_steps=12,
        verbosity_level=20,  # capture detailed trace for debugging
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on a system prompt and persist the results."""

    parser = argparse.ArgumentParser(description="Run the finance-domain QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with full reasoning trace")
    args = parser.parse_args()

    # 1️⃣  Load system prompt --------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent ----------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist results -----------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
