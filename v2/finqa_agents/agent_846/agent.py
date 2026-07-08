#!/usr/bin/env python3
"""
agent.py
========
Re-implementation of the wrapper that connects *smolagents* with the
``tools_augmented.py`` helper layer.  The previous version failed because the
`@tool` wrapper used by *smolagents* requires every parameter mentioned in the
function signature to be documented inside the docstring.  This file fixes the
missing *Args* sections so that JSON schema generation succeeds.

CLI arguments
-------------
--system_prompt_file   Path to the system-prompt text file.
--model_name           OpenAI-compatible chat model name (default: gpt-3.5-turbo-0613).
--api_key              API key for the model provider.
--api_base             Optional custom base URL for the API endpoint.
--output               File where the agent’s single-word answer will be written.
--output_verbose       File where the full tool-call / reasoning transcript will
                       be stored as JSON (useful for debugging).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency: *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – env is prepared during eval
    raise ImportError(
        "The 'smolagents' package is required. Install it via 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific low-level functions (imported from tools_augmented)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_assumption_categories,
    list_assumption_changes_for_category,
    list_fiscal_years_for_change,
    get_latest_fiscal_year,
    get_impact_for_change_and_year,
    compare_impacts,
    get_average_impact_for_category,  # intentionally a distractor
)

###############################################################################
# Wrap every helper in a *smolagents* tool object with FULL docstrings
###############################################################################


@_tool
def list_assumption_categories_tool() -> List[str]:
    """Return every assumption *category* contained in the database."""

    return list_assumption_categories()


@_tool
def list_assumption_changes_for_category_tool(category_name: str) -> List[str]:
    """List every assumption-change description that belongs to *category_name*.

    Args:
        category_name: The exact name of the category whose changes you want
            to inspect (e.g. "Discount rate").

    Returns:
        A list of textual assumption-change descriptors.
    """

    return list_assumption_changes_for_category(category_name)


@_tool
def list_fiscal_years_for_change_tool(change_description: str) -> List[int]:
    """Return the fiscal years for which *change_description* has data.

    Args:
        change_description: Exact text of an assumption-change entry (e.g.
            ".5% decrease in discount rate").

    Returns:
        A list of integers representing fiscal years.
    """

    return list_fiscal_years_for_change(change_description)


@_tool
def get_latest_fiscal_year_tool() -> int:
    """Return the most recent fiscal year available in the dataset."""

    return get_latest_fiscal_year()


@_tool
def get_impact_for_change_and_year_tool(change_description: str, fiscal_year: int) -> float:
    """Retrieve the impact on pension expense for one assumption change.

    Args:
        change_description: Exact textual description of the assumption change.
        fiscal_year: Fiscal year for which the impact should be returned.

    Returns:
        Impact on pension expense expressed in *millions* of USD.
    """

    return get_impact_for_change_and_year(change_description, fiscal_year)


@_tool
def compare_impacts_tool(value_a: float, value_b: float) -> str:
    """Compare two numeric impacts.

    Args:
        value_a: First numeric value.
        value_b: Second numeric value.

    Returns:
        "greater" if *value_a* > *value_b*;
        "less"    if *value_a* < *value_b*;
        "equal"   otherwise.
    """

    return compare_impacts(value_a, value_b)


# --- Distractor tool -------------------------------------------------------
@_tool
def get_average_impact_for_category_tool(category_name: str, fiscal_year: int) -> float:
    """Return the *average* impact for all changes within a category.

    This helper is **not required** for the optimal solution but is exposed to
    provide additional branches for the agent’s reasoning tree.

    Args:
        category_name: Exact name of the category (e.g. "Compensation rate").
        fiscal_year:   Fiscal year of interest (e.g. 2015).

    Returns:
        Average impact on pension expense in millions of USD.
    """

    return get_average_impact_for_category(category_name, fiscal_year)


###############################################################################
# Agent factory
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent."""

    tool_objects = [
        list_assumption_categories_tool,
        list_assumption_changes_for_category_tool,
        list_fiscal_years_for_change_tool,
        get_latest_fiscal_year_tool,
        get_impact_for_change_and_year_tool,
        compare_impacts_tool,
        get_average_impact_for_category_tool,  # distractor
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=12,
        verbosity_level=20,  # include tool traces in verbose output
        return_full_result=True,
    )


###############################################################################
# Main CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401 – simple script
    """Run the agent on the provided system prompt and store the results."""

    parser = argparse.ArgumentParser(description="Execute the pension-expense QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True, help="Path for the final one-word answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="Path for the full reasoning / tool-call transcript (JSON)",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist results
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()