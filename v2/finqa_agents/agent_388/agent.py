import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents import Tool, ToolCallingAgent
from smolagents.tools import tool as _tool

# ---------------------------------------------------------------------------
# Domain-specific functions implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years as _list_available_years,
    get_opening_balance as _get_opening_balance,
    list_movement_categories as _list_movement_categories,
    get_movement_amount as _get_movement_amount,
    get_category_description as _get_category_description,
    get_share_repurchase_total_cost as _get_share_repurchase_total_cost,
    get_company_name as _get_company_name,
)

# ---------------------------------------------------------------------------
# Wrap each Python function into a smolagents Tool.
# IMPORTANT:  The docstrings **must** include Args / Returns sections because
# smolagents parses them to build the JSON schema for tool calling.
# ---------------------------------------------------------------------------

@_tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years for which uncertain-tax-position data exists.

    Returns:
        A list of fiscal years available in the database.  Example: ``[2013, 2014, 2015]``.
    """
    return _list_available_years()


@_tool
def get_opening_balance_tool(year: int) -> float:
    """Return the January-1 opening balance for *year*.

    Args:
        year: Fiscal year (e.g., ``2015``).

    Returns:
        Opening balance in millions of U.S. dollars.  Example: ``191.0``.
    """
    return _get_opening_balance(year)


@_tool
def list_movement_categories_tool(year: int) -> List[str]:
    """List movement category codes that have entries for *year*.

    Args:
        year: Fiscal year of interest.

    Returns:
        A list of category codes such as ``["ADD_CURR", "FX"]``.
    """
    return _list_movement_categories(year)


@_tool
def get_movement_amount_tool(year: int, category_code: str) -> float:
    """Return the total amount for a movement category within a year.

    Args:
        year: Fiscal year (e.g., ``2015``).
        category_code: Movement category code (e.g., ``"ADD_CURR"``).

    Returns:
        Amount in millions of USD (positive or negative).
    """
    return _get_movement_amount(year, category_code)


@_tool
def get_category_description_tool(category_code: str) -> str:
    """Provide a human-readable description of a movement category.

    Args:
        category_code: Code whose description is requested.

    Returns:
        Description string.
    """
    return _get_category_description(category_code)

# ----------------------- Noise / distraction tools -------------------------

@_tool
def get_share_repurchase_total_cost_tool(year: int) -> Optional[float]:
    """Return total cost of share repurchases for *year* (irrelevant).

    Args:
        year: Fiscal year.

    Returns:
        Total cost in millions of USD, or ``None`` if not available.
    """
    return _get_share_repurchase_total_cost(year)


@_tool
def get_company_name_tool() -> str:
    """Return the company name stored in the metadata table (irrelevant)."""
    return _get_company_name()

# ---------------------------------------------------------------------------
# Helper to build the agent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to all defined tools."""

    tool_objects: List[Tool] = [
        list_available_years_tool,
        get_opening_balance_tool,
        list_movement_categories_tool,
        get_movement_amount_tool,
        get_category_description_tool,
        get_share_repurchase_total_cost_tool,  # noise
        get_company_name_tool,                 # noise
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # capture reasoning for debugging
        return_full_result=True,
    )
    return agent

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial-analysis agent with tool use.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing full agent reasoning & tool calls.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name (default: gpt-3.5-turbo-0613)")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model provider (if required).")
    parser.add_argument("--api_base", default=None, help="Base URL for the API (if using a proxy / Alt provider).")

    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()