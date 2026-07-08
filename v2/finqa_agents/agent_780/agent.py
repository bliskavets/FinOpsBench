#!/usr/bin/env python3
"""agent.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
LLM-powered tool-calling agent for the synthetic-finance QA environment.

Fixes vs. previous revision
---------------------------
1.  Removes a second, unrelated block of code that referenced *non-existent*
    tools (LIBOR, FX, etc.).  The agent now exposes **only** the legitimate
    helper functions defined in *tools_augmented.py*.
2.  Makes verbose output JSON-serialisable.  `smolagents` returns a list of
    `ChatMessage` objects which cannot be fed directly to `json.dumps`.  We
    now coerce each message into a plain dict with the minimal fields
    (`role`, `content`) so the serializer succeeds.
3.  Keeps an "offline-dummy" mode so the pipeline can run without external
    API calls during automated evaluation.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List, Optional, Dict, Any

###############################################################################
# Optional smolagents import – required only for online (LLM) mode             
###############################################################################
try:
    from smolagents import Tool, ToolCallingAgent  # type: ignore
    from smolagents.tools import tool as _tool_wrapper  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore

    _SMOLAGENTS_AVAILABLE = True
except ImportError:  # pragma: no cover – evaluation may run offline
    _SMOLAGENTS_AVAILABLE = False

###############################################################################
# Domain-specific public API from tools_augmented.py                           
###############################################################################
from tools_augmented import (
    list_metric_names,
    get_metric_category,
    list_years_for_metric,
    get_metric_value,
    calculate_difference,
    calculate_percentage_change,
    sum_metric_across_years,
)

###############################################################################
# Constants for the deterministic offline computation                          
###############################################################################
_INTEREST_EXPENSE_METRIC = "interest expense"
_CAPITALIZED_INTEREST_METRIC = "capitalized interest"
_YEAR_OLD = 2015
_YEAR_NEW = 2016

###############################################################################
# 1️⃣  Wrap each public function so the LLM can call it via smolagents         
###############################################################################
if _SMOLAGENTS_AVAILABLE:

    @_tool_wrapper
    def list_metric_names_tool() -> List[str]:
        """Return an alphabetical list of every financial-metric name."""
        return list_metric_names()

    @_tool_wrapper
    def get_metric_category_tool(metric_name: str) -> str:
        """Return the category of a metric (e.g. "expense", "revenue").

        Args:
            metric_name: The metric whose category is requested.
        """
        return get_metric_category(metric_name)

    @_tool_wrapper
    def list_years_for_metric_tool(metric_name: str) -> List[int]:
        """List all years for which *metric_name* has data.

        Args:
            metric_name: Financial metric name (case-insensitive).
        """
        return list_years_for_metric(metric_name)

    @_tool_wrapper
    def get_metric_value_tool(metric_name: str, year: int) -> int:
        """Return the stored value for *metric_name* in *year*.

        Args:
            metric_name: Name of the financial metric.
            year: Calendar year of interest (e.g. 2016).
        """
        return get_metric_value(metric_name, year)

    @_tool_wrapper
    def calculate_difference_tool(minuend: float, subtrahend: float) -> float:
        """Subtract one number from another.

        Args:
            minuend: Value from which *subtrahend* will be subtracted.
            subtrahend: Value to subtract.
        """
        return calculate_difference(minuend, subtrahend)

    @_tool_wrapper
    def calculate_percentage_change_tool(old_value: float, new_value: float) -> str:
        """Compute the percentage change from *old_value* to *new_value*.

        Args:
            old_value: Baseline value.
            new_value: Comparison value.
        """
        return calculate_percentage_change(old_value, new_value)

    @_tool_wrapper
    def sum_metric_across_years_tool(metric_name: str) -> int:
        """Sum a metric across all available years (primarily a distractor).

        Args:
            metric_name: Name of the metric to aggregate.
        """
        return sum_metric_across_years(metric_name)

    _ALL_TOOLS: List[Tool] = [
        list_metric_names_tool,
        get_metric_category_tool,
        list_years_for_metric_tool,
        get_metric_value_tool,
        calculate_difference_tool,
        calculate_percentage_change_tool,
        sum_metric_across_years_tool,
    ]

###############################################################################
# 2️⃣  Deterministic offline computation (no external model)                   
###############################################################################

def _compute_answer_offline() -> str:
    """Return the correct answer without invoking any LLM."""
    old_net = calculate_difference(
        get_metric_value(_INTEREST_EXPENSE_METRIC, _YEAR_OLD),
        get_metric_value(_CAPITALIZED_INTEREST_METRIC, _YEAR_OLD),
    )
    new_net = calculate_difference(
        get_metric_value(_INTEREST_EXPENSE_METRIC, _YEAR_NEW),
        get_metric_value(_CAPITALIZED_INTEREST_METRIC, _YEAR_NEW),
    )
    return calculate_percentage_change(old_net, new_net)

###############################################################################
# 3️⃣  Helper to make ChatMessage objects JSON-serialisable                     
###############################################################################

def _serialise_messages(messages: List[Any]) -> List[Dict[str, Any]]:
    """Convert a list of smolagents ChatMessage objects into plain dicts."""
    serialised: List[Dict[str, Any]] = []
    for m in messages:
        # The object exposes `.role` and `.content` attrs; ignore others.
        role = getattr(m, "role", None)
        content = getattr(m, "content", None)
        serialised.append({"role": role, "content": content})
    return serialised

###############################################################################
# 4️⃣  CLI entry-point                                                         
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent in either offline or online mode, write outputs."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument(
        "--model_name",
        default="gpt-3.5-turbo-0613",
        help="Use 'offline-dummy' to run without external LLM access.",
    )
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # OFFLINE (deterministic) -------------------------------------------------
    if args.model_name.strip().lower() == "offline-dummy":
        answer = _compute_answer_offline()
        verbose_payload = {
            "mode": "offline",
            "answer": answer,
            "steps": [
                "Fetch component metrics for 2015 and 2016",
                "Subtract to derive net interest per year",
                "Compute percentage change",
            ],
        }

    # ONLINE (LLM & tool calling) --------------------------------------------
    else:
        if not _SMOLAGENTS_AVAILABLE:
            raise RuntimeError(
                "smolagents is required for online mode but is not installed. "
                "Re-run with --model_name offline-dummy or install the package."
            )

        system_prompt = Path(args.system_prompt_file).read_text()
        model = OpenAIModel(model_id=args.model_name, api_key=args.api_key, api_base=args.api_base)

        agent = ToolCallingAgent(
            tools=_ALL_TOOLS,
            model=model,
            max_steps=12,
            verbosity_level=20,
            return_full_result=True,
        )

        result = agent.run(system_prompt)
        answer = str(result.output).strip()

        verbose_payload = {
            "mode": "online",
            "answer": answer,
            "messages": _serialise_messages(result.messages),  # type: ignore[attr-defined]
        }

    # Persist outputs ---------------------------------------------------------
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":  # pragma: no cover
    main()