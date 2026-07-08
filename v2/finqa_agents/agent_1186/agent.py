#!/usr/bin/env python3
"""
agent.py
========
A *smolagents* Tool-Calling agent wired to the **augmented** synthetic
finance tool-set.  It will read a system-prompt, run the LLM, and emit:
    1. A plain-text file with the concise final answer.
    2. A JSON file containing the full reasoning / tool-call trace.

The previous version of this file raised a
`DocstringParsingException` because some tool-wrapper docstrings lacked a
proper *Args* section for **every** parameter, which the `smolagents`
JSON-schema generator requires.  This edition fixes those docstrings and
removes stale, unrelated code fragments that were accidentally appended
in an earlier commit.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# External dependency – provided by the evaluation harness
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – guaranteed in eval env
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-level business logic (augmented tool-set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id_by_name,
    get_quarterly_tax_benefit_balance,
    compute_percentage_change,
    format_as_percent,
    list_companies,
    get_yearly_average_tax_benefit,
    get_company_name_by_ticker,
)

###############################################################################
# 1.  Wrap each underlying Python function into a *smolagents* Tool
###############################################################################


@_make_tool
def get_company_id_by_name_tool(company_name: str) -> int:  # noqa: D401
    """Return the *company_id* associated with *company_name*.

    Args:
        company_name: Canonical legal name of the company, e.g. "Aon".

    Returns:
        The integer primary-key used internally in the database.
    """
    return get_company_id_by_name(company_name)


@_make_tool
def get_quarterly_tax_benefit_balance_tool(company_id: int, year: int, quarter: int) -> float:  # noqa: E501,D401
    """Retrieve the quarter-end balance of unrecognised tax benefits.

    Args:
        company_id: Internal identifier returned by *get_company_id_by_name*.
        year: 4-digit calendar year (e.g. 2009).
        quarter: Quarter number (1, 2, 3 or 4).

    Returns:
        Balance in **millions of USD** for the specified company/period.
    """
    return get_quarterly_tax_benefit_balance(company_id, year, quarter)


@_make_tool
def compute_percentage_change_tool(previous_value: float, current_value: float) -> float:  # noqa: D401,E501
    """Compute the percentage change between two numeric values.

    Args:
        previous_value: The baseline value (denominator in the formula).
        current_value:  The new value whose change is being measured.

    Returns:
        Percentage change calculated as ``(current − previous) / previous × 100``.
        A negative number indicates a decrease.
    """
    return compute_percentage_change(previous_value, current_value)


@_make_tool
def format_as_percent_tool(value: float, decimals: int = 1) -> str:  # noqa: D401
    """Format a floating-point percentage as a human-readable string.

    Args:
        value:     Numeric percentage to format (e.g. -10.523).
        decimals:  Number of digits after the decimal point (default **1**).

    Returns:
        String representation such as "-10.5%".
    """
    return format_as_percent(value, decimals)

###############################################################################
# 2.  *Auxiliary / decoy* tools – increase the search space for the LLM
###############################################################################


@_make_tool
def list_companies_tool() -> List[Tuple[int, str, str]]:  # noqa: D401
    """List all companies present in the synthetic database.

    Returns:
        A list of ``(company_id, name, ticker)`` tuples sorted by *company_id*.
    """
    return list_companies()


@_make_tool
def get_yearly_average_tax_benefit_tool(company_id: int, year: int) -> float:  # noqa: D401,E501
    """Return the arithmetic mean of the four quarterly balances for *year*.

    Args:
        company_id: Internal identifier of the company.
        year:       4-digit calendar year.

    Returns:
        Average balance (millions USD) across all four quarters.
    """
    return get_yearly_average_tax_benefit(company_id, year)


@_make_tool
def get_company_name_by_ticker_tool(ticker: str) -> str:  # noqa: D401
    """Resolve a stock-exchange *ticker* to the company’s legal name.

    Args:
        ticker: Stock symbol such as "AON".

    Returns:
        The canonical company name (e.g. "Aon").
    """
    return get_company_name_by_ticker(ticker)

###############################################################################
# 3.  Build the ToolCallingAgent
###############################################################################


def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and configure a *smolagents* ToolCallingAgent.

    Args:
        model_name: Name / id of the chat model to use (e.g. "gpt-3.5-turbo-0613").
        api_key:    API key for the model provider (OpenAI).
        api_base:   Optional custom API base URL.

    Returns:
        A fully-configured `ToolCallingAgent` instance.
    """

    tool_suite = [
        # Core tools required for the optimal reasoning path
        get_company_id_by_name_tool,
        get_quarterly_tax_benefit_balance_tool,
        compute_percentage_change_tool,
        format_as_percent_tool,
        # Auxiliary / distraction tools
        list_companies_tool,
        get_yearly_average_tax_benefit_tool,
        get_company_name_by_ticker_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_suite,
        model=model,
        max_steps=12,          # generous budget
        verbosity_level=20,    # include reasoning trace in the result
        return_full_result=True,
    )

###############################################################################
# 4.  CLI entry-point
###############################################################################


def main() -> None:  # noqa: D401
    """Execute the agent on a system prompt and save plain & verbose outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent (synthetic environment)")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Path to write the agent's concise answer")
    parser.add_argument("--output_verbose", required=True, help="Path to write verbose JSON trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Load system prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ------------------------------------------------------------------
    # 2️⃣  Build and run the agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # ------------------------------------------------------------------
    # 3️⃣  Persist results
    # ------------------------------------------------------------------
    # (a) concise answer
    Path(args.output).write_text(agent_result.output.strip(), encoding="utf-8")

    # (b) verbose reasoning trace
    verbose_payload = {
        "output": agent_result.output,
        "messages": [m.__dict__ if hasattr(m, "__dict__") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
