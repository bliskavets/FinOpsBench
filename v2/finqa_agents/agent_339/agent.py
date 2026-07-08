import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_for_sale_security_categories,
    list_all_security_categories,
    is_category_available_for_sale,
    get_lot_codes_for_category,
    get_lot_acquisition_cost,
    get_lot_latest_fair_value,
    get_average_fair_value_for_category,
)

# ---------------------------------------------------------------------------
#  Tool wrappers – each helper is exposed to the LLM as a callable *tool*.
#  Every docstring follows Google-style so that **smolagents** can build a
#  JSON schema automatically (all args are documented).
# ---------------------------------------------------------------------------


@_make_tool
def list_available_for_sale_security_categories_tool() -> List[str]:
    """Return the names of all security categories that are classified as
    available-for-sale (AFS).

    Returns:
        List[str]: A sorted list with every AFS security-category name.
    """

    return list_available_for_sale_security_categories()


@_make_tool
def list_all_security_categories_tool() -> List[str]:
    """Return the names of every security category present in the database.

    Returns:
        List[str]: A sorted list with **all** security-category names,
        regardless of accounting classification.
    """

    return list_all_security_categories()


@_make_tool
def is_category_available_for_sale_tool(category_name: str) -> bool:
    """Tell whether *category_name* is classified as available-for-sale.

    Args:
        category_name (str): The exact name of the security category to
            inspect.

    Returns:
        bool: ``True`` if the category is AFS, otherwise ``False``.
    """

    return is_category_available_for_sale(category_name)


@_make_tool
def get_lot_codes_for_category_tool(category_name: str) -> List[str]:
    """Return all individual lot codes that belong to a given category.

    Args:
        category_name (str): The security-category name whose lots should be
            listed.

    Returns:
        List[str]: A list of lot-code strings.
    """

    return get_lot_codes_for_category(category_name)


@_make_tool
def get_lot_acquisition_cost_tool(lot_code: str) -> float:
    """Return the historical acquisition *cost* (in millions of USD) for a lot.

    Args:
        lot_code (str): The identifier of the lot.

    Returns:
        float: Acquisition cost in *millions* of USD.
    """

    return get_lot_acquisition_cost(lot_code)


@_make_tool
def get_lot_latest_fair_value_tool(lot_code: str) -> float:
    """Return the most recent *fair value* (in millions of USD) recorded for a lot.

    Args:
        lot_code (str): The identifier of the lot.

    Returns:
        float: Latest fair value in *millions* of USD.
    """

    return get_lot_latest_fair_value(lot_code)


@_make_tool
def get_average_fair_value_for_category_tool(category_name: str) -> float:
    """Return the average of the latest fair values across all lots in a category.

    This helper is *supplementary* – it is **not** required for the optimal
    solution path but may be useful for exploratory reasoning.

    Args:
        category_name (str): The security-category name.

    Returns:
        float: Average of the latest fair values (millions USD). If the
        category has no lots, the function returns ``0.0``.
    """

    return get_average_fair_value_for_category(category_name) or 0.0


# ---------------------------------------------------------------------------
# Helper to build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create an instance of ToolCallingAgent wired to the full toolset.

    Args:
        model_name (str): The chat-model identifier (e.g. *gpt-3.5-turbo*).
        api_key (Optional[str]): API key for the model provider.
        api_base (Optional[str]): Optional custom base URL.

    Returns:
        ToolCallingAgent: A ready-to-use agent.
    """

    tools = [
        list_available_for_sale_security_categories_tool,
        list_all_security_categories_tool,
        is_category_available_for_sale_tool,
        get_lot_codes_for_category_tool,
        get_lot_acquisition_cost_tool,
        get_lot_latest_fair_value_tool,
        get_average_fair_value_for_category_tool,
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
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM-powered agent and save both short and verbose outputs."""

    parser = argparse.ArgumentParser(description="Run the financial reasoning agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store verbose run data")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="Model provider API key")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (if any)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs (trim any accidental whitespace)
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "final_output": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
