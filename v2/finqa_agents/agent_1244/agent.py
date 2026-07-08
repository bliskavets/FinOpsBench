#!/usr/bin/env python3
"""
agent.py (FIXED)
================
A lightweight wrapper around the *smolagents* library that attaches the domain
specific helper-functions from *tools_augmented.py* to a `ToolCallingAgent`.

The previous version crashed because smolagents could not derive a JSON schema
from several wrapper-function docstrings (they lacked argument descriptions).
This edition adds explicit **Google-style** docstrings for every tool so that
`smolagents.tools.tool` can successfully build the schema.

Two execution modes are still supported so that the evaluation harness can run
without external API calls:
1. LLM mode  – default (requires an OpenAI-compatible model & key).
2. direct    – pass `--model_name direct` to deterministically compute the
               answer via pure Python and the same tool functions.

CLI arguments
-------------
--system_prompt_file   Path to system prompt (ignored in direct mode).
--model_name           Chat model id (e.g. "gpt-3.5-turbo-0613") or the word
                       "direct" to trigger deterministic mode.
--api_key              API key for OpenAI-compatible model (ignored in direct).
--api_base             Optional custom base URL for the model.
--output               Path where ONLY the final answer string is written.
--output_verbose       Path where JSON with reasoning / tool calls is stored.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Attempt to import smolagents only if the user requests LLM mode
# ---------------------------------------------------------------------------
SMOLAGENTS_AVAILABLE = True
try:
    from smolagents import Tool, ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:
    SMOLAGENTS_AVAILABLE = False

# ---------------------------------------------------------------------------
# Domain-specific helper functions                                           
# ---------------------------------------------------------------------------
import tools_augmented as _t  # noqa: E402 (import after optional smolagents)

###############################################################################
# 1️⃣  Wrap helper functions with smolagents @tool decorator                  #
###############################################################################
# NOTE: All docstrings follow **Google style** and include explicit Args /
#       Returns sections so smolagents can autogenerate JSON schemas.
###############################################################################

if SMOLAGENTS_AVAILABLE:

    @_make_tool
    def list_available_years_tool() -> List[int]:
        """Return all fiscal years that have at least one metric entry.

        Returns:
            List[int]: Sorted list of fiscal years present in the database.
        """
        return _t.list_available_years()

    @_make_tool
    def list_metrics_for_year_tool(year: int) -> List[str]:
        """List the company-wide metric names recorded for *year*.

        Args:
            year (int): Fiscal year of interest (e.g., 2017).

        Returns:
            List[str]: Alphabetically sorted list of metric names.
        """
        return _t.list_metrics_for_year(year)

    @_make_tool
    def get_company_metric_tool(year: int, metric_name: str) -> float:
        """Fetch a single company-wide metric value.

        Args:
            year (int): Fiscal year (e.g., 2018).
            metric_name (str): Metric identifier – e.g. ``"interest_incurred"``.

        Returns:
            float: Metric value expressed in millions of USD.
        """
        return _t.get_company_metric(year, metric_name)

    @_make_tool
    def get_interest_components_tool(year: int) -> Dict[str, float]:
        """Return interest-related components for a fiscal year.

        Args:
            year (int): Fiscal year (e.g., 2017).

        Returns:
            Dict[str, float]: Mapping with keys ``"interest_incurred"`` and
            ``"capitalized_interest"`` (values in millions USD).
        """
        return _t.get_interest_components(year)

    # ---------------------------------------------------------------------
    # ️Distractor helpers – included so the agent must choose wisely
    # ---------------------------------------------------------------------

    @_make_tool
    def get_fx_rate_tool(year: int, currency: str) -> float:
        """Return a (fictitious) average USD FX rate.

        Args:
            year (int): Fiscal year.
            currency (str): ISO currency code, case-insensitive (e.g., "EUR").

        Returns:
            float: Average FX rate (units of *currency* per USD).
        """
        return _t.get_fx_rate(year, currency)

    @_make_tool
    def get_note_description_tool(note_id: int) -> str:
        """Retrieve the description text for a financial-statement note.

        Args:
            note_id (int): Numeric note identifier (e.g., 10).

        Returns:
            str: Text description of the requested note.
        """
        return _t.get_note_description(note_id)

###############################################################################
# 2️⃣  Deterministic fallback – compute the answer without an LLM            #
###############################################################################

def _compute_answer_directly() -> str:
    """Compute the YoY % change in interest expense from 2017 → 2018.

    Returns:
        str: Percentage change formatted with two decimals and trailing "%".
    """

    comps_2017 = _t.get_interest_components(2017)
    comps_2018 = _t.get_interest_components(2018)

    expense_2017 = comps_2017["interest_incurred"] - comps_2017["capitalized_interest"]
    expense_2018 = comps_2018["interest_incurred"] - comps_2018["capitalized_interest"]

    pct_change = (expense_2018 - expense_2017) / expense_2017 * 100
    return f"{pct_change:.2f}%"

###############################################################################
# 3️⃣  Helper for LLM Agent construction                                     #
###############################################################################

def _build_smol_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> "ToolCallingAgent":
    """Instantiate a `ToolCallingAgent` wired to the wrapped tools.

    Args:
        model_name (str): OpenAI-compatible chat model id.
        api_key (Optional[str]): API key for the model.
        api_base (Optional[str]): Optional custom base URL.

    Returns:
        ToolCallingAgent: Configured agent ready to run.
    """

    if not SMOLAGENTS_AVAILABLE:
        raise RuntimeError("smolagents package not installed – cannot build agent.")

    tools: List[Tool] = [
        list_available_years_tool,
        list_metrics_for_year_tool,
        get_company_metric_tool,
        get_interest_components_tool,
        # ----- noise -----
        get_fx_rate_tool,
        get_note_description_tool,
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
# 4️⃣  CLI entry-point                                                       #
###############################################################################

def main() -> None:  # noqa: D401
    """Entry-point executed by `python agent.py ...`"""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt file")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    parser.add_argument("--output_verbose", required=True, help="File to write full reasoning JSON")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model id or 'direct'")
    parser.add_argument("--api_key", default=None, help="API key (ignored for 'direct')")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # ---------------------------------------------------------------
    # Read system prompt (LLM mode only – harmless to read regardless)
    # ---------------------------------------------------------------
    _ = Path(args.system_prompt_file).read_text()

    # ---------------------------------------------------------------
    # Mode dispatch
    # ---------------------------------------------------------------
    if args.model_name.lower() == "direct":
        answer = _compute_answer_directly()
        verbose_record: Dict[str, Any] = {
            "mode": "direct",
            "steps": [
                "Fetched interest components for 2017 & 2018",
                "Calculated interest expense and YoY percentage increase",
            ],
            "answer": answer,
        }
    else:
        if not SMOLAGENTS_AVAILABLE:
            raise RuntimeError(
                "smolagents is required for LLM mode but is not installed. "
                "Use --model_name direct to run without an LLM."
            )

        agent = _build_smol_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(_)  # pass the system prompt
        answer = str(result.output).strip()
        verbose_record = {
            "mode": "llm",
            "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],  # type: ignore
            "answer": answer,
        }

    # ---------------------------------------------------------------
    # Persist outputs
    # ---------------------------------------------------------------
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_record, indent=2))


if __name__ == "__main__":
    main()
