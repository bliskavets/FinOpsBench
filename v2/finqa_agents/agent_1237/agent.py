#!/usr/bin/env python3
"""
agent.py
========
A **cleaned-up** agent wrapper that interfaces an LLM (via the `smolagents`
package) with the augmented tool-set created for the synthetic financial
scenario.

Fixes applied versus the previous faulty version
------------------------------------------------
1. **Removed duplicated / irrelevant code** (LIBOR, FX tools etc.).
2. **Serialisation bug fixed** – `result.messages` coming from
   `smolagents.ToolCallingAgent.run()` are already dict-like objects, therefore
   calling `.to_dict()` raised `AttributeError`.  We now serialise them safely
   regardless of their exact runtime type.

CLI arguments (all are required unless stated otherwise):
    --system_prompt_file   Path to the system prompt text file.
    --output               Where to write the agent's *final* answer (plain text).
    --output_verbose       Where to write a JSON dump of the full reasoning /
                           tool-call trace.
    --model_name           Chat model identifier (default: gpt-3.5-turbo-0613).
    --api_key              OpenAI API key (optional, falls back to env var).
    --api_base             Alternative OpenAI base URL (optional).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

###############################################################################
# Third-party imports – the evaluation environment is expected to provide them.
###############################################################################
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run this agent. "
        "Install it via 'pip install smolagents'."
    ) from exc

###############################################################################
# Domain-specific helper functions – imported from our *augmented* tool kit.
###############################################################################
from tools_augmented import (
    list_categories,
    list_years_for_category,
    list_items_for_category_year,
    get_amount_for_item,
    get_total_amount_for_category_year,
    get_random_marketing_spend,
)

###############################################################################
# Wrap each helper in a `smolagents` Tool with properly documented doc-strings
# so JSON-schema generation succeeds.
###############################################################################


@make_tool
def list_categories_tool() -> List[str]:
    """Return every high-level category present in the finance database.

    Returns:
        list[str]: All category names ordered alphabetically.
    """
    return list_categories()


@make_tool
def list_years_for_category_tool(category_name: str) -> List[int]:
    """List every fiscal year available for the specified *category*.

    Args:
        category_name (str): Category whose years you wish to inspect (case-insensitive).
    Returns:
        list[int]: Sorted list of fiscal years for which data exists.
    """
    return list_years_for_category(category_name)


@make_tool
def list_items_for_category_year_tool(category_name: str, year: int) -> List[str]:
    """Return all item labels recorded in a given *(category, year)* bucket.

    Args:
        category_name (str): Category to search (case-insensitive).
        year (int): Fiscal year (e.g. 2013).
    Returns:
        list[str]: Alphabetically sorted item names.
    """
    return list_items_for_category_year(category_name, year)


@make_tool
def get_amount_for_item_tool(category_name: str, year: int, item_name: str) -> Optional[float]:
    """Fetch the monetary amount for an exact (category, year, item) triple.

    Args:
        category_name (str): Category name, case-insensitive.
        year (int): Fiscal year (e.g. 2013).
        item_name (str): Exact item label (case-insensitive).
    Returns:
        float | None: Dollar amount (in millions) if present, else *None*.
    """
    return get_amount_for_item(category_name, year, item_name)


# ---- Distractor tools (still exposed because the system prompt lists them) ---

@make_tool
def get_total_amount_for_category_year_tool(category_name: str, year: int) -> Optional[float]:
    """Return the sum of *all* items within a (category, year) slice.

    Args:
        category_name (str): Category to aggregate.
        year (int): Fiscal year.
    Returns:
        float | None: Aggregate amount in millions, or *None*.
    """
    return get_total_amount_for_category_year(category_name, year)


@make_tool
def get_random_marketing_spend_tool(year: int) -> Optional[float]:
    """Fetch a random marketing-spend line for the given year (pure noise).

    Args:
        year (int): Fiscal year from which to sample a marketing item.
    Returns:
        float | None: Amount of the randomly chosen marketing spend (millions) or *None*.
    """
    return get_random_marketing_spend(year)

###############################################################################
# Helper to build the agent instance.
###############################################################################


def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a `ToolCallingAgent` wired to all available tools."""

    tools = [
        list_categories_tool,
        list_years_for_category_tool,
        list_items_for_category_year_tool,
        get_amount_for_item_tool,
        get_total_amount_for_category_year_tool,
        get_random_marketing_spend_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        model=model,
        tools=tools,
        max_steps=12,       # ample but safe
        verbosity_level=0,  # keep stdout clean; full trace saved separately
        return_full_result=True,
    )

###############################################################################
# Utility for robust message serialisation (handles multiple runtime shapes).
###############################################################################

def _serialise_message(msg: Any) -> Any:  # noqa: ANN401 – may return Any
    """Convert a message object to a JSON-serialisable form."""
    # Most recent smolagents returns dicts already.
    if isinstance(msg, dict):
        return msg
    # Some older versions expose `.to_dict()`
    if hasattr(msg, "to_dict"):
        try:
            return msg.to_dict()  # type: ignore[call-arg]
        except Exception:  # pragma: no cover – fallback
            pass
    # Fallback to `str` representation
    return str(msg)

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # pragma: no cover – executed by evaluator
    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & invoke agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "answer": result.output,
        "messages": [_serialise_message(m) for m in result.messages] if isinstance(result.messages, list) else result.messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()