#!/usr/bin/env python
"""
agent.py – fixed version
========================
Runs an LLM agent (via the `smolagents` library) inside the synthetic finance
environment.  The previous iteration crashed because the docstrings of two
functions that are exposed as *tools* were missing **Args:** sections – the
`smolagents` JSON-schema generator therefore raised a
`DocstringParsingException`.

Changes compared to the faulty version
--------------------------------------
1. Added full Google-style docstrings (with *Args* and *Returns* sections) to
   every function that is decorated with `@tool`.  This satisfies
   `smolagents`' docstring parser.
2. Removed the duplicate / unrelated second half of the old file that exposed
   LIBOR & FX distraction tools which are **not** part of our environment (and
   would lead to `ImportError`).  Only the *real* tax-adjustment tools remain.
3. Kept the JSON-serialisation helper so that `--output_verbose` contains a
   fully serialisable trace of the conversation and tool calls.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – library is present in eval env
    raise ImportError(
        "The 'smolagents' Python package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool wrappers (the ones we actually have)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_adjustment_categories,
    get_available_years_for_category,
    get_quarterly_adjustment,
    get_currency_rate,  # distraction – intentionally exposed
)


@_make_tool
def list_adjustment_categories_tool() -> List[str]:
    """Return all tax-adjustment category names.

    Returns:
        List[str]: Alphabetically sorted category names that exist in the
        ledger.  Example: ["international_operations", "nondeductible_expenses", …]
    """

    return list_adjustment_categories()


@_make_tool
def get_available_years_for_category_tool(category_name: str) -> List[int]:
    """Return the fiscal years for which *category_name* contains data.

    Args:
        category_name (str): Exact name of the adjustment category as returned
            by `list_adjustment_categories_tool` (e.g. "international_operations").

    Returns:
        List[int]: Sorted list of years (e.g. `[2016, 2017, 2018]`).  An empty
        list means the category does not exist or has no data.
    """

    return get_available_years_for_category(category_name)


@_make_tool
def get_quarterly_adjustment_tool(year: int, category_name: str, quarter: int) -> Optional[float]:
    """Return a single quarterly adjustment amount.

    Args:
        year (int): Fiscal year (e.g. `2018`).
        category_name (str): Adjustment category name.
        quarter (int): Quarter number **1 to 4**.

    Returns:
        Optional[float]: Signed numeric value of the adjustment for the given
        (year, quarter, category).  `None` if no record exists.
    """

    return get_quarterly_adjustment(year, category_name, quarter)


@_make_tool
def get_currency_rate_tool(day: str, currency: str) -> Optional[float]:
    """Fetch a (mostly irrelevant) FX rate from the *currency_rates* table.

    Args:
        day (str): Calendar date in ISO format "YYYY-MM-DD".
        currency (str): ISO currency code, e.g. "USD", "EUR".

    Returns:
        Optional[float]: The synthetic exchange-rate value or `None` if the
        combination is not present.  This tool is unrelated to the tax-rate
        question and exists merely as potential distraction.
    """

    return get_currency_rate(day, currency)


# ---------------------------------------------------------------------------
# Helper – build the smolagents ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(*, model_name: str = "gpt-3.5-turbo-0613", api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:  # noqa: D401
    """Instantiate and configure the LLM agent bound to our tools."""

    tools = [
        list_adjustment_categories_tool,
        get_available_years_for_category_tool,
        get_quarterly_adjustment_tool,
        get_currency_rate_tool,  # distraction but exposed
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# JSON helper – make ChatMessage objects serialisable
# ---------------------------------------------------------------------------

def _serialisable_messages(msgs: List[Any]) -> List[Dict[str, Any]]:
    """Convert smolagents' `ChatMessage` objects into JSON-serialisable dicts."""

    serialised: List[Dict[str, Any]] = []
    for m in msgs:
        d: Dict[str, Any] = {
            "role": getattr(m, "role", None),
            "content": getattr(m, "content", None),
        }
        # Optional fields
        if hasattr(m, "name") and m.name is not None:
            d["name"] = m.name
        if hasattr(m, "tool_calls") and m.tool_calls is not None:
            d["tool_calls"] = json.loads(json.dumps(m.tool_calls, default=str))
        serialised.append(d)
    return serialised


# ---------------------------------------------------------------------------
# Main CLI driver
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – imperative voice for scripts
    """Run the agent and write answer / verbose trace to disk."""

    parser = argparse.ArgumentParser(description="Run the synthetic finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for full reasoning / tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="API key (if the backend requires one)")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Instantiate agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    # 3️⃣  Execute
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 4️⃣  Persist plain answer
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # 5️⃣  Persist verbose trace
    verbose_payload: Dict[str, Any] = {
        "final_answer": final_answer,
        "messages": _serialisable_messages(result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()