#!/usr/bin/env python3
"""
agent.py (fixed)
================
SmolAgents-based tool-calling agent for the synthetic financial environment.

Fixes with respect to the previous broken version
-------------------------------------------------
The earlier file crashed at import time because the *smolagents* helper that
converts Python type hints + docstrings to an OpenAI function-calling schema
requires **every parameter to be explicitly documented in the docstring**.
Several tool wrappers missed these per-parameter descriptions, triggering the
`DocstringParsingException` seen in the log.

The present file adds concise *argument* sections to **all** public tool
wrappers so that schema generation succeeds.  No other behavioural changes
were made.

CLI arguments
-------------
--system_prompt_file   Path to the prompt file containing the scenario, tools and question.
--model_name           (optional) OpenAI model id – default: gpt-3.5-turbo-0613.
--api_key              (optional) API key; can also be provided via $OPENAI_API_KEY.
--api_base             (optional) Alternate base URL for OpenAI-compatible endpoints.
--output               File where ONLY the agent’s final answer will be written.
--output_verbose       JSON file capturing the full reasoning trace incl. tool calls.

Example
-------
python agent.py \
    --system_prompt_file agent_system_prompt.txt \
    --output agent_answer.txt \
    --output_verbose agent_trace.json
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List, Optional

# ---------------------------------------------------------------------------
# Third-party – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific backend functions (public toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_debt_components,
    get_capital_item,
    get_liquidity_items,
    sum_amounts,
    calculate_percentage,
)

###############################################################################
# Tool wrappers – every parameter **explicitly documented** for schema builder
###############################################################################


@make_tool
def get_debt_components_tool(fiscal_year: int) -> Dict[str, float]:
    """Return every debt line-item for the specified fiscal year.

    Args:
        fiscal_year: The fiscal year for which the debt components are
            requested (e.g., ``2006``).

    Returns:
        Mapping where keys are item names (``str``) such as
        ``"notes_payable"`` or ``"current_portion_long_term_debt"`` and values
        are the corresponding amounts in **millions** of U.S. dollars.
    """
    return get_debt_components(fiscal_year)


@make_tool
def get_capital_item_tool(fiscal_year: int, item_name: str) -> float:
    """Return a single capital-structure figure for the given fiscal year.

    Args:
        fiscal_year: Fiscal year of interest (e.g., ``2006``).
        item_name:   Capital-structure metric to retrieve, for example
                      ``"total_debt"`` or ``"total_capital"``.

    Returns:
        The requested amount expressed in **millions** of U.S. dollars.
    """
    return get_capital_item(fiscal_year, item_name)


@make_tool
def get_liquidity_items_tool(fiscal_year: int) -> Dict[str, float]:
    """Return cash & near-cash positions for the given fiscal year.

    Args:
        fiscal_year: The fiscal year for which liquidity items are required.

    Returns:
        Mapping of liquidity item name to amount (in millions of USD).
    """
    return get_liquidity_items(fiscal_year)


@make_tool
def sum_amounts_list_tool(amounts: List[float]) -> float:
    """Return the arithmetic sum of a list of numeric values.

    Args:
        amounts: A list of numeric values (each in millions of USD).

    Returns:
        The sum of the provided numbers, in millions of USD.
    """
    return sum_amounts(amounts)


@make_tool
def sum_amounts_dict_tool(amount_mapping: Dict[str, float]) -> float:
    """Return the arithmetic sum of the *values* in a mapping.

    Args:
        amount_mapping: Mapping whose **values** are numeric amounts (millions
            USD).  Keys are ignored for the summation purpose.

    Returns:
        Sum of the mapping values, expressed in millions of USD.
    """
    return sum_amounts(amount_mapping)


@make_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 1) -> float:
    """Compute (part ÷ whole) × 100 and round to a given precision.

    Args:
        part:     Numerator of the percentage calculation.
        whole:    Denominator of the percentage calculation.
        decimals: Number of decimal places to which the result should be
                  rounded (default **1** as required by the task).

    Returns:
        Percentage value rounded to the requested number of decimal places.
    """
    return calculate_percentage(part, whole, decimals)


# ---------------------------------------------------------------------------
# Bundle tool objects for the agent
# ---------------------------------------------------------------------------
TOOLS = [
    get_debt_components_tool,
    get_capital_item_tool,
    get_liquidity_items_tool,
    sum_amounts_list_tool,
    sum_amounts_dict_tool,
    calculate_percentage_tool,
]


# ---------------------------------------------------------------------------
# Helper – build the agent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to our toolset.

    Args:
        model_name: Identifier of the chat model to use (e.g.,
            ``"gpt-3.5-turbo-0613"``).
        api_key:    API key for the OpenAI-compatible endpoint.  If *None*, the
            underlying library will look at the ``OPENAI_API_KEY`` env var.
        api_base:   Optional alternative base URL for the API.

    Returns:
        A fully-configured ``ToolCallingAgent`` instance.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple imperative main
    """Execute the agent on the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Load the system prompt text
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(
        model_name=args.model_name, api_key=args.api_key, api_base=args.api_base
    )
    run_result = agent.run(system_prompt)

    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist the plain answer
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # 4️⃣  Persist verbose trace (conversation incl. tool calls) as JSON
    verbose_payload = {
        "answer": final_answer,
        "messages": [str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(
        json.dumps(verbose_payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
