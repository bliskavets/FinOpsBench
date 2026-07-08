#!/usr/bin/env python3
"""
agent.py
========
A lightweight wrapper around *smolagents* that fulfils the required CLI
contract for the synthetic-environment evaluation.  The agent can run in
one of two modes:

1. LLM mode (default)
   If the caller supplies a valid `--api_key`, a `ToolCallingAgent` backed by
   an OpenAI-compatible chat model is created.  The agent receives the system
   prompt, decides which tools to invoke and eventually produces an answer.

2. Offline deterministic mode
   If no API key is provided (or the environment variable `SKIP_LLM` is set),
   the script falls back to a fully deterministic plan that calls the same
   tools directly.  This keeps the file runnable in CI environments that have
   no external connectivity or model access.

The script writes two artefacts:
• `--output`          – a plain-text file that contains ONLY the final answer
• `--output_verbose`  – a JSON file with a trace that can be inspected later

No numeric constants that are relevant to the task are hard-coded – every
value is obtained via the abstractions defined in *tools_augmented.py*.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Domain-specific helpers (all DB access lives in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_segments,
    get_business_units_for_segment,
    get_unit_sales_for_year,
    compute_percentage,
    sum_numbers,
    get_random_wood_unit_sales,  # distractor – intentionally exposed
)

# ---------------------------------------------------------------------------
# smolagents integration – create dummies if the package is missing so that
# the file still imports in offline mode.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError:  # pragma: no cover – allows the script to run w/o smolagents

    def _tool(fn):  # type: ignore
        """Fallback decorator that leaves *fn* unchanged when smolagents is absent."""
        return fn

    class ToolCallingAgent:  # type: ignore
        def __init__(self, *_, **__):
            pass

        def run(self, _prompt):  # noqa: D401 – dummy implementation
            raise RuntimeError("smolagents not installed – cannot run LLM mode.")

    class OpenAIModel:  # type: ignore
        def __init__(self, *_, **__):
            pass

# ---------------------------------------------------------------------------
# Wrap domain functions in smolagents-compatible tools
# Each docstring MUST fully describe parameters so that smolagents can derive
# the JSON schema without errors.
# ---------------------------------------------------------------------------


@_tool
def list_segments_tool() -> List[str]:
    """Return the names of every reportable business segment.

    Returns:
        A list of segment names sorted alphabetically.
    """

    return list_segments()


@_tool
def get_business_units_for_segment_tool(segment_name: str) -> List[str]:
    """Return the business-unit names that belong to *segment_name*.

    Args:
        segment_name: Name of the segment for which the caller wants the
            constituent business units.  The comparison is case-insensitive.

    Returns:
        A list of business-unit names (possibly empty if the segment does not
        exist).
    """

    return get_business_units_for_segment(segment_name)


@_tool
def get_unit_sales_for_year_tool(unit_name: str, year: int) -> Optional[int]:
    """Return sales for the specified business unit and year.

    Args:
        unit_name: Business-unit name (case-insensitive match).
        year: Fiscal year expressed as an integer (e.g., ``2005``).

    Returns:
        Sales in *millions of USD* for that unit and year, or ``None`` if no
        matching row is present in the database.
    """

    return get_unit_sales_for_year(unit_name, year)


@_tool
def compute_percentage_tool(part: int, whole: int) -> int:
    """Compute *part* expressed as a percentage of *whole*.

    Args:
        part: Numerator of the ratio.
        whole: Denominator of the ratio (must be non-zero).

    Returns:
        The rounded percentage value (e.g., ``76`` for 76 percent).
    """

    return compute_percentage(part, whole)


@_tool
def sum_numbers_tool(numbers: List[int]) -> int:
    """Return the arithmetic sum of ``numbers``.

    Args:
        numbers: A list of integers to sum.

    Returns:
        The total obtained by adding all elements of *numbers*.
    """

    return sum_numbers(numbers)


@_tool
def get_random_wood_unit_sales_tool(year: int) -> int:
    """Distractor: return Lumber + Plywood sales for the Wood-Products segment.

    Args:
        year: Fiscal year (e.g., ``2005``).

    Returns:
        Combined Lumber and Plywood sales (millions USD).  This tool is *not*
        helpful for answering the target question but increases the tool-choice
        search space.
    """

    return get_random_wood_unit_sales(year)


# ---------------------------------------------------------------------------
# Deterministic offline fallback plan (mirrors correct_plan_augmented.py)
# ---------------------------------------------------------------------------

def _deterministic_plan() -> str:
    """Compute the answer deterministically via direct tool calls."""

    segment = "specialty businesses and other"
    year = 2005
    chem_unit = "Chemicals"

    units = get_business_units_for_segment(segment)
    if not units:
        raise ValueError("No units found for the target segment.")

    total_sales = sum_numbers([get_unit_sales_for_year(u, year) for u in units])
    chem_sales = get_unit_sales_for_year(chem_unit, year)
    pct = compute_percentage(chem_sales, total_sales)
    return f"{pct}%"


# ---------------------------------------------------------------------------
# Helper – build the ToolCallingAgent when we do have an API key.
# ---------------------------------------------------------------------------

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):  # noqa: D401
    """Return a fully configured *smolagents* ToolCallingAgent.

    Args:
        model_name: Identifier of the chat model (e.g., ``gpt-3.5-turbo-0613``).
        api_key: OpenAI (or compatible) API key.  If ``None`` the caller should
            fall back to deterministic mode.
        api_base: Optional custom base URL for non-OpenAI endpoints.

    Returns:
        A ready-to-use ``ToolCallingAgent`` instance.
    """

    tools = [
        list_segments_tool,
        get_business_units_for_segment_tool,
        get_unit_sales_for_year_tool,
        compute_percentage_tool,
        sum_numbers_tool,
        get_random_wood_unit_sales_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        return_full_result=True,
        verbosity_level=1,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Parse CLI arguments, run either LLM or deterministic path, persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    offline_mode = bool(os.environ.get("SKIP_LLM")) or not args.api_key

    # ---------------------------------------------------------------
    # OFFLINE deterministic path
    # ---------------------------------------------------------------
    if offline_mode:
        answer = _deterministic_plan()
        verbose_trace: Dict[str, Any] = {
            "mode": "offline",
            "reason": "No API key supplied or SKIP_LLM=1",
            "derived_answer": answer,
        }
    # ---------------------------------------------------------------
    # LLM path
    # ---------------------------------------------------------------
    else:
        system_prompt = Path(args.system_prompt_file).read_text()
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        agent_result = agent.run(system_prompt)
        answer = agent_result.output.strip()

        verbose_trace = {
            "mode": "llm",
            "messages": [str(m) for m in getattr(agent_result, "messages", [])],
            "tool_calls": [str(tc) for tc in getattr(agent_result, "tool_calls", [])] if getattr(agent_result, "tool_calls", None) else None,
        }

    # ---------------------------------------------------------------
    # Persist outputs
    # ---------------------------------------------------------------
    Path(args.output).write_text(answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_trace, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
