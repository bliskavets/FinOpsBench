import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Third-party dependency – supplied by the evaluation harness
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – the package is present in eval env
    sys.stderr.write(
        "The 'smolagents' package is required to run the agent. "
        "Install it via `pip install smolagents` before execution.\n"
    )
    raise exc

# ---------------------------------------------------------------------------
# Domain-specific primitives imported from the augmented tools layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_companies,
    get_company_id_by_name,
    get_total_dividends_paid,
    get_quarterly_dividends_per_share,
    aggregate_dividend_per_share,
    # Distractors
    get_share_repurchases,
    get_recent_stock_price,
)

###############################################################################
# Tool wrappers – every function MUST include Google-style docstrings with a
# description for *every* argument.  This is a strict requirement of
# `smolagents` for generating the JSON schema that powers tool calling.
###############################################################################


@_make_tool
def list_all_companies_tool() -> List[Dict[str, Any]]:
    """Return a catalogue of all companies in the synthetic finance database.

    Returns:
        list[dict]:
            Each dictionary contains the keys ``company_id`` (int), ``name`` (str)
            and ``ticker`` (str).
    """
    return list_all_companies()


@_make_tool
def get_company_id_by_name_tool(company_name: str) -> Optional[int]:
    """Look up a company by *exact* name and return its numeric identifier.

    Args:
        company_name: The full legal name of the company as stored in the DB.

    Returns:
        Optional[int]: Numeric identifier if the company is found, otherwise
        ``None``.
    """
    return get_company_id_by_name(company_name)


@_make_tool
def get_total_dividends_paid_tool(
    company_id: int,
    fiscal_year: int,
    currency: str = "USD",
) -> Optional[float]:
    """Return *total* cash dividends **paid** (in millions) for a fiscal year.

    Args:
        company_id: Numeric identifier of the company (see
            ``list_all_companies``).
        fiscal_year: Fiscal year of interest (e.g. 2015).
        currency: ISO currency code. Rows with a different currency are ignored.
            Defaults to "USD".

    Returns:
        Optional[float]: Amount in millions of the stated currency, or ``None``
        if no matching row exists.
    """
    return get_total_dividends_paid(company_id, fiscal_year, currency=currency)


@_make_tool
def get_quarterly_dividends_per_share_tool(
    company_id: int,
    fiscal_year: int,
    currency: str = "USD",
) -> List[Tuple[int, float]]:
    """Return per-share dividend declarations for each quarter of a fiscal year.

    Args:
        company_id: Numeric identifier of the company.
        fiscal_year: Fiscal year of interest.
        currency: Currency filter. Defaults to "USD".

    Returns:
        list[tuple[int, float]]: Sorted list of ``(quarter, per_share_amount)``
        tuples. The list is empty when no data are available.
    """
    return get_quarterly_dividends_per_share(company_id, fiscal_year, currency=currency)


@_make_tool
def aggregate_dividend_per_share_tool(
    company_id: int,
    fiscal_year: int,
    currency: str = "USD",
) -> Optional[float]:
    """Return the *year-total* per-share dividend amount.

    Args:
        company_id: Numeric identifier of the company.
        fiscal_year: Fiscal year in question.
        currency: Currency filter. Defaults to "USD".

    Returns:
        Optional[float]: Sum of the four quarters, or ``None`` if unavailable.
    """
    return aggregate_dividend_per_share(company_id, fiscal_year, currency=currency)


# ---------------------------- Distractor wrappers ---------------------------


@_make_tool
def get_share_repurchases_tool(company_id: int, fiscal_year: int) -> Optional[float]:
    """Amount spent on share repurchases (distractor information).

    Args:
        company_id: Numeric identifier of the company.
        fiscal_year: Fiscal year of interest.

    Returns:
        Optional[float]: Amount in millions if available, else ``None``.
    """
    return get_share_repurchases(company_id, fiscal_year)


@_make_tool
def get_recent_stock_price_tool(company_id: int, trade_date: str) -> Optional[float]:
    """Closing stock price on a specific date (distractor information).

    Args:
        company_id: Numeric identifier of the company.
        trade_date: Date in ISO format ``YYYY-MM-DD``.

    Returns:
        Optional[float]: Closing price if available, else ``None``.
    """
    return get_recent_stock_price(company_id, trade_date)


###############################################################################
# Agent factory
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a `ToolCallingAgent` instance wired to all available tools.

    Args:
        model_name: Identifier of the chat model (e.g. ``gpt-3.5-turbo-0613``).
        api_key: API key for the model provider (if required).
        api_base: Alternative API base URL (optional).

    Returns:
        ToolCallingAgent: Configured agent ready for execution.
    """

    tools = [
        list_all_companies_tool,
        get_company_id_by_name_tool,
        get_total_dividends_paid_tool,
        get_quarterly_dividends_per_share_tool,
        aggregate_dividend_per_share_tool,
        # Distractors
        get_share_repurchases_tool,
        get_recent_stock_price_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        return_full_result=True,
        verbosity_level=20,
    )


###############################################################################
# CLI entry-point – conforms to the benchmark's required interface
###############################################################################

def main() -> None:  # noqa: D401 – simple script entry-point
    """Run the LLM agent and persist both final answer and verbose trace."""

    parser = argparse.ArgumentParser(description="Run the financial reasoning agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if required)")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's *final answer* will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning steps & tool calls",
    )

    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # The smolagents result object exposes `.output` for the final answer.
    final_answer: str = result.output if hasattr(result, "output") else str(result)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer.strip(), encoding="utf-8")

    verbose_payload = {
        "final_answer": final_answer.strip(),
        "messages": [
            m.to_dict() if hasattr(m, "to_dict") else str(m) for m in getattr(result, "messages", [])
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
