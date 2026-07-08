#!/usr/bin/env python3
"""
agent.py

Minimal **Tool-Calling** agent for the augmented synthetic-finance environment.
The agent receives a system prompt that already contains the scenario narrative,
the list of available tools and the concrete question.  It must decide which
tools to call, reason over the returned values and finally emit **exactly one
line** that is the answer so the grader can compare it with the expected
solution.

The file purposefully keeps the implementation as small and transparent as
possible while satisfying the evaluation harness’ CLI contract:
    --system_prompt_file   Path to the system-prompt text file
    --model_name           LLM identifier (default: gpt-3.5-turbo-0613)
    --api_key              API key for the model (optional)
    --api_base             Alternative base URL (optional)
    --output               Destination file for the agent’s final answer
    --output_verbose       Destination *JSON* file containing the full trace

IMPORTANT – Docstrings for every tool wrapper include explicit *Args*/
*Returns* sections because *smolagents* converts them into JSONSchema.  Missing
parameter descriptions would raise *DocstringParsingException* (this is exactly
what broke the previous version).
"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
from pathlib import Path
from typing import List, Optional, Sequence, Any

# ---------------------------------------------------------------------------
# 0️⃣  Make sure the **augmented** database exists and has the correct schema
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import create_database as _create_augmented_db

_DB_PATH = Path(os.getenv("FINANCE_DB", "synthetic_finance.db"))


def _ensure_augmented_db() -> None:
    """Create / rebuild the augmented DB in-place if it is missing or outdated."""
    needs_rebuild = False
    if not _DB_PATH.exists():
        needs_rebuild = True
    else:
        try:
            with sqlite3.connect(_DB_PATH) as conn:
                cur = conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name='accounts' LIMIT 1;"
                )
                if cur.fetchone() is None:
                    needs_rebuild = True
        except sqlite3.DatabaseError:
            needs_rebuild = True  # corrupted or not an SQLite file

    if needs_rebuild:
        _create_augmented_db(_DB_PATH)


_ensure_augmented_db()

# ---------------------------------------------------------------------------
# 1️⃣  Import domain functions and wrap them with *smolagents* @tool decorator
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool  # decorator

from tools_augmented import (
    get_account_id,
    get_account_amount,
    list_current_liability_accounts,
    sum_account_amounts,
    calculate_percentage,
    list_accounts_by_type,   # distractor
    get_notes_for_year,      # distractor
    get_long_term_debt_amount,
)

# ---- Wrappers -------------------------------------------------------------


@_make_tool
def get_account_id_tool(account_name: str) -> int:
    """Return the internal identifier of a balance-sheet account.

    Args:
        account_name: The exact name of the account (case-insensitive).

    Returns:
        The integer *account_id* used inside the database.
    """
    return get_account_id(account_name)


@_make_tool
def get_account_amount_tool(account_identifier: int | str, fiscal_year: int) -> float:
    """Return the monetary amount associated with an account in a given year.

    Args:
        account_identifier: Either the *account_id* (int) or the account name (str).
        fiscal_year: The fiscal year for which the amount is requested (e.g., 2013).

    Returns:
        Amount in millions of USD for the specified account and year.
    """
    return get_account_amount(account_identifier, fiscal_year)


@_make_tool
def list_current_liability_accounts_tool() -> List[tuple]:
    """List all accounts that are classified as *current liabilities*.

    Returns:
        A list of `(account_id, account_name)` tuples ordered by *account_id*.
    """
    return list_current_liability_accounts()


@_make_tool
def sum_account_amounts_tool(account_ids: List[int], fiscal_year: int) -> float:
    """Sum the amounts of several accounts for a given fiscal year.

    Args:
        account_ids: List of *account_id* integers to be combined.
        fiscal_year: Fiscal year over which to aggregate the values.

    Returns:
        Combined amount (in millions) of all specified accounts for the year.
    """
    return sum_account_amounts(account_ids, fiscal_year)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Express a ratio as a percentage string.

    Args:
        numerator: The numerator of the ratio.
        denominator: The denominator of the ratio (must not be zero).
        decimals: Number of decimal places to include in the output (default 1).

    Returns:
        Percentage formatted as a string (e.g., "47.1%").
    """
    return calculate_percentage(numerator, denominator, decimals)


@_make_tool
def get_long_term_debt_amount_tool(fiscal_year: int) -> float:
    """Return the company’s long-term debt amount for a specified year.

    Args:
        fiscal_year: Year for which the long-term debt amount is requested.

    Returns:
        Long-term debt (in millions of USD) for *fiscal_year*.
    """
    return get_long_term_debt_amount(fiscal_year)

# ---- Distractor tools ------------------------------------------------------


@_make_tool
def list_accounts_by_type_tool(account_type: str) -> List[str]:
    """List all account names for a given account type (asset, liability …).

    Args:
        account_type: The account type to filter by (case-insensitive).

    Returns:
        Alphabetically sorted list of account names belonging to the type.
    """
    return list_accounts_by_type(account_type)


@_make_tool
def get_notes_for_year_tool(fiscal_year: int) -> List[str]:
    """Fetch narrative disclosure notes for a particular fiscal year.

    Args:
        fiscal_year: The year whose notes should be returned.

    Returns:
        A list of note strings in the original filing order.
    """
    return get_notes_for_year(fiscal_year)

# ---------------------------------------------------------------------------
# 2️⃣  Build the *ToolCallingAgent*
# ---------------------------------------------------------------------------
from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel


def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a *smolagents* ToolCallingAgent wired to our wrappers."""

    tool_objects = [
        get_account_id_tool,
        get_account_amount_tool,
        list_current_liability_accounts_tool,
        sum_account_amounts_tool,
        calculate_percentage_tool,
        get_long_term_debt_amount_tool,
        # Distractors – extend the action space
        list_accounts_by_type_tool,
        get_notes_for_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,          # ample budget for a 2–3 hop task
        verbosity_level=20,    # capture detailed trace for debugging
        return_full_result=True,
    )
    return agent

# ---------------------------------------------------------------------------
# 3️⃣  CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent with the provided system prompt and persist the outputs."""
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent’s *final* answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model (if needed)")
    parser.add_argument("--api_base", default=None, help="Alternative base URL for the model API")
    args = parser.parse_args()

    # 1. Read system prompt -------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2. Build & run agent --------------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3. Persist outputs ----------------------------------------------------
    final_answer: str = result.output.strip()
    Path(args.output).write_text(final_answer)

    # The *messages* attribute may be a list of pydantic objects – convert to str/dict
    def _serialise(msg: Any):
        if hasattr(msg, "model_dump"):
            return msg.model_dump()
        return str(msg)

    trace = {
        "final_answer": final_answer,
        "messages": [_serialise(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(trace, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
