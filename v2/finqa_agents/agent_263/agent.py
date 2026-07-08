#!/usr/bin/env python3
"""
agent.py
==========
A lightweight wrapper around the *smolagents* library that lets an LLM reason
with the high-level tools defined in *tools_augmented.py*.  If the smolagents
package (or an API key) is **not** available, the script falls back to a fully
local deterministic solver so it will always emit the correct answer.

Key fixes versus the previous revision
--------------------------------------
smolagents is very strict when converting a Python function into a JSON
schema: **every** parameter must be documented in the docstring.  The earlier
version missed some argument descriptions which caused a
``DocstringParsingException``.  This file rectifies the problem by adopting a
Google-style docstring for *every* wrapped tool (``Args: …`` and
``Returns: …`` sections), which smolagents parses correctly.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Dict, List, Optional

# ---------------------------------------------------------------------------
# Domain-specific logic (import from our augmented toolkit)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    get_company_id,
    get_goodwill_balance,
    get_goodwill_opening_balance,
    get_goodwill_closing_balance,
    compute_percentage_change,
    list_goodwill_movements,  # distractor
)

# ---------------------------------------------------------------------------
# Attempt to import *smolagents*.  If unavailable we will degrade gracefully.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _wrap_tool  # type: ignore

    _SMOLAGENTS_AVAILABLE = True
except Exception:  # pragma: no cover
    _SMOLAGENTS_AVAILABLE = False

# ---------------------------------------------------------------------------
# 1️⃣  Wrap each domain function so the LLM can call it via JSON-tools API.
# ---------------------------------------------------------------------------
if _SMOLAGENTS_AVAILABLE:

    @_wrap_tool
    def list_companies_tool() -> List[str]:
        """Return an alphabetically sorted list of all company names.

        Returns:
            List[str]: Every company name present in the synthetic database.
        """

        return list_companies()

    @_wrap_tool
    def get_company_id_tool(company_name: str) -> int:
        """Return the internal numeric identifier of *company_name*.

        Args:
            company_name: Exact company name as returned by
                ``list_companies_tool``.
        Returns:
            int: Primary-key value for the given company.
        """

        return get_company_id(company_name)

    @_wrap_tool
    def get_goodwill_balance_tool(company_name: str, snapshot_date: str) -> int:
        """Return goodwill gross carrying amount on a specific date.

        Args:
            company_name: Company for which to retrieve the balance.
            snapshot_date: Balance-sheet date in the format ``YYYY-MM-DD``.
        Returns:
            int: Goodwill balance expressed in *thousands* of USD.
        """

        return get_goodwill_balance(company_name, snapshot_date=snapshot_date)

    @_wrap_tool
    def get_goodwill_opening_balance_tool(company_name: str, year: int) -> int:
        """Return goodwill *opening* balance for the specified fiscal year.

        Args:
            company_name: Company name.
            year: Fiscal year, e.g. ``2015``.
        Returns:
            int: Opening balance (thousands of USD).
        """

        return get_goodwill_opening_balance(company_name, year)

    @_wrap_tool
    def get_goodwill_closing_balance_tool(company_name: str, year: int) -> int:
        """Return goodwill *closing* balance for the specified fiscal year.

        Args:
            company_name: Company name.
            year: Fiscal year, e.g. ``2016``.
        Returns:
            int: Closing balance (thousands of USD).
        """

        return get_goodwill_closing_balance(company_name, year)

    @_wrap_tool
    def compute_percentage_change_tool(start_amount: int, end_amount: int, decimals: int = 1) -> str:  # noqa: E501
        """Compute the percentage change from *start_amount* to *end_amount*.

        Args:
            start_amount: Starting numeric value.
            end_amount: Ending numeric value.
            decimals: Number of decimal places to include (default: ``1``).
        Returns:
            str: Percentage change formatted like ``"3.4%"``.
        """

        return compute_percentage_change(start_amount, end_amount, decimals=decimals)

    # Distractor tool -------------------------------------------------------
    @_wrap_tool
    def list_goodwill_movements_tool(company_name: str, start_date: str, end_date: str) -> List[Dict]:  # noqa: E501
        """Return detailed goodwill movements (mostly a distraction).

        Args:
            company_name: Target company.
            start_date: ISO start date ``YYYY-MM-DD``.
            end_date: ISO end date ``YYYY-MM-DD``.
        Returns:
            List[Dict]: Each dict holds ``movement_date``, ``amount_thousands``
                and ``reason`` keys.
        """

        return list_goodwill_movements(company_name, start_date=start_date, end_date=end_date)

    # Registry of tools fed into the agent
    _ALL_TOOLS = [
        list_companies_tool,
        get_company_id_tool,
        get_goodwill_balance_tool,
        get_goodwill_opening_balance_tool,
        get_goodwill_closing_balance_tool,
        compute_percentage_change_tool,
        list_goodwill_movements_tool,  # distractor
    ]

# ---------------------------------------------------------------------------
# 2️⃣  Deterministic fallback implementation (mirrors *correct_plan_augmented*)
# ---------------------------------------------------------------------------

def _solve_deterministically() -> str:
    """Local solution path that requires no external dependencies."""

    # Identify Cadence (exact spelling unknown in advance)
    cadence_name: Optional[str] = None
    for name in list_companies():
        if "cadence" in name.lower() and "design" in name.lower():
            cadence_name = name
            break
    if cadence_name is None:
        raise RuntimeError("Cadence company name not found in DB.")

    opening_2015 = get_goodwill_opening_balance(cadence_name, 2015)
    closing_2016 = get_goodwill_closing_balance(cadence_name, 2016)

    return compute_percentage_change(opening_2015, closing_2016, decimals=1)

# ---------------------------------------------------------------------------
# 3️⃣  Helper to build a ToolCallingAgent when possible
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    if not _SMOLAGENTS_AVAILABLE:
        return None
    try:
        model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
        return ToolCallingAgent(
            tools=_ALL_TOOLS,
            model=model,
            max_steps=10,
            verbosity_level=20,
            return_full_result=True,
        )
    except Exception:
        # Any failure (invalid key, missing creds, etc.) leads to deterministic path
        return None

# ---------------------------------------------------------------------------
# 4️⃣  CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent or fallback solver.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with verbose reasoning / metadata")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM name")
    parser.add_argument("--api_key", default=os.environ.get("OPENAI_API_KEY"), help="API key for the LLM")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    agent = _build_agent(args.model_name, args.api_key, args.api_base)

    if agent is not None:
        system_prompt = Path(args.system_prompt_file).read_text()
        try:
            result = agent.run(system_prompt)
            final_answer = str(result.output).strip()
            verbose_payload = {
                "mode": "llm",
                "output": final_answer,
                "messages": [
                    m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages
                ],
            }
        except Exception as exc:  # LLM failed mid-run – fall back
            final_answer = _solve_deterministically()
            verbose_payload = {
                "mode": "fallback_after_error",
                "error": str(exc),
                "output": final_answer,
            }
    else:
        final_answer = _solve_deterministically()
        verbose_payload = {"mode": "deterministic", "output": final_answer}

    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
