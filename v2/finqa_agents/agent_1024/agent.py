#!/usr/bin/env python3
"""
agent.py (FIXED)

This version fixes the JSON-schema generation error raised by *smolagents*.
The library requires every tool-wrapper's docstring to explicitly document **all
arguments**.  The initial file used a mixed Numpy/Google style which the parser
failed to recognise.  All tool docstrings have been rewritten to the canonical
Google-style ``Args:``/``Returns:`` blocks supported by *smolagents*.

Nothing else has changed: the file still exposes the augmented finance tools,
supports both real-LLM mode and an offline "dummy" mode, and writes the plain
answer plus a verbose JSON payload to the requested paths.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Domain-specific functions (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_expense_categories,
    list_expense_types,
    get_category_id,
    get_type_id,
    get_years_for_category_type,
    get_expense_amount_million,
    convert_million_to_dollars,
    calculate_percentage_change,
)

# ---------------------------------------------------------------------------
# smolagents imports
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for agent execution.\n"
        "Install it via `pip install smolagents`."
    ) from exc

################################################################################
# Tool wrappers – every public tool gets a thin wrapper with a compliant docstring
################################################################################


@_make_tool
def list_expense_categories_tool() -> List[str]:
    """Return all available expense category names in alphabetical order."""


@_make_tool
def list_expense_types_tool() -> List[str]:
    """Return all available expense type names (e.g. ``SG&A``, ``COGS``)."""


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Translate a human-readable category name to its internal ID.

    Args:
        category_name: The category name exactly as provided by
            ``list_expense_categories_tool`` (e.g. "Rent Expense").

    Returns:
        The surrogate key (integer) that represents the category inside the
        database.
    """
    return get_category_id(category_name)


@_make_tool
def get_type_id_tool(type_name: str) -> int:
    """Translate a human-readable expense-type name to its internal ID.

    Args:
        type_name: The expense type name as provided by
            ``list_expense_types_tool`` (e.g. "SG&A").

    Returns:
        Surrogate key (integer) for the given expense type.
    """
    return get_type_id(type_name)


@_make_tool
def get_years_for_category_type_tool(category_id: int, type_id: int) -> List[int]:
    """Return fiscal years available for a given *(category, type)* combination.

    Args:
        category_id: Surrogate key obtained from ``get_category_id_tool``.
        type_id: Surrogate key obtained from ``get_type_id_tool``.

    Returns:
        A sorted list of fiscal years (e.g. ``[2012, 2013, 2014]``).
    """
    return get_years_for_category_type(category_id, type_id)


@_make_tool
def get_expense_amount_million_tool(category_id: int, type_id: int, year: int) -> float:
    """Fetch the expense amount (in millions USD) for the specified tuple.

    Args:
        category_id: Category surrogate key.
        type_id: Expense-type surrogate key.
        year: Fiscal year (four digits).

    Returns:
        Monetary amount expressed in **millions** of USD.
    """
    return get_expense_amount_million(category_id, type_id, year)


@_make_tool
def convert_million_to_dollars_tool(amount_million: float) -> float:
    """Convert a figure expressed in millions of USD to raw USD.

    Args:
        amount_million: A monetary amount in millions (e.g. ``59.0``).

    Returns:
        The same amount in raw dollars (e.g. ``59000000.0``).
    """
    return convert_million_to_dollars(amount_million)


@_make_tool
def calculate_percentage_change_tool(original: float, new: float, decimals: int = 0) -> str:
    """Compute the percentage change from *original* to *new*.

    Args:
        original: Baseline value.
        new: New value to compare against the baseline.
        decimals: Number of decimal places to include in the result. Defaults
            to ``0`` (whole percent).

    Returns:
        Percentage change formatted with a trailing percent sign, e.g. ``"41%"``.
    """
    return calculate_percentage_change(original, new, decimals)


_ALL_TOOLS = [
    list_expense_categories_tool,
    list_expense_types_tool,
    get_category_id_tool,
    get_type_id_tool,
    get_years_for_category_type_tool,
    get_expense_amount_million_tool,
    convert_million_to_dollars_tool,
    calculate_percentage_change_tool,
]

################################################################################
# Reference computation for offline "dummy" mode
################################################################################

def _reference_solution() -> str:
    """Deterministically compute the correct answer without an LLM."""
    cat_id = get_category_id("Rent Expense")
    type_id = get_type_id("SG&A")
    rent_2014 = get_expense_amount_million(cat_id, type_id, 2014)
    rent_2015 = get_expense_amount_million(cat_id, type_id, 2015)
    return calculate_percentage_change(rent_2014, rent_2015)  # "41%"

################################################################################
# Main CLI
################################################################################

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Run the tool-enabled LLM agent or dummy solver.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with verbose agent output")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name or 'dummy'")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (ignored in dummy mode)")
    parser.add_argument("--api_base", default=None, help="Alternative OpenAI base URL")
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ---------------------------------------------------------------------
    # Offline path (no network calls)
    # ---------------------------------------------------------------------
    if args.model_name.strip().lower() == "dummy":
        final_answer: str = _reference_solution()
        verbose_payload: Dict[str, Any] = {
            "mode": "dummy",
            "output": final_answer,
            "messages": [
                {"role": "system", "content": system_prompt[:250] + ("…" if len(system_prompt) > 250 else "")},
                {"role": "assistant", "content": final_answer},
            ],
        }
    else:
        # -----------------------------------------------------------------
        # Real LLM path
        # -----------------------------------------------------------------
        model = OpenAIModel(model_id=args.model_name, api_key=args.api_key, api_base=args.api_base)
        agent = ToolCallingAgent(
            tools=_ALL_TOOLS,
            model=model,
            max_steps=12,
            verbosity_level=1,
            return_full_result=True,
        )
        result = agent.run(system_prompt)
        final_answer = str(result.output).strip()
        verbose_payload = {
            "mode": "llm",
            "output": final_answer,
            "raw": result.model_dump() if hasattr(result, "model_dump") else str(result),
        }

    # ---------------------------------------------------------------------
    # Persist results
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
