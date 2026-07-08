import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_valuation_methods,
    get_valuation_method_id,
    list_inventory_categories,
    get_inventory_category_id,
    get_net_inventory_amount,
    compute_percentage_change,
    get_random_inventory_amount,
)

###############################################################################
# Tool wrappers – each helper is decorated with @tool so the LLM can call it
###############################################################################

@make_tool
def list_valuation_methods_tool() -> List[str]:
    """Return every inventory-valuation method present in the database."""
    return list_valuation_methods()


@make_tool
def get_valuation_method_id_tool(method_name: str) -> int:
    """Translate a valuation-method *name* to its internal numeric ID.

    Args:
        method_name: The human-readable name of the valuation method
            (for example, "fifo" or "lifo").

    Returns:
        The integer ID used inside the database for the supplied method name.
    """
    return get_valuation_method_id(method_name)


@make_tool
def list_inventory_categories_tool() -> List[str]:
    """Return every inventory category available (e.g., merchandise, product_core)."""
    return list_inventory_categories()


@make_tool
def get_inventory_category_id_tool(category_name: str) -> int:
    """Convert an inventory-category *name* to its numeric ID.

    Args:
        category_name: Human-readable category name such as "merchandise".

    Returns:
        The integer ID for the specified category inside the database.
    """
    return get_inventory_category_id(category_name)


@make_tool
def get_net_inventory_amount_tool(year: int, valuation_method_id: int, category_id: int) -> int:
    """Return the NET inventory balance for a given year / valuation method / category.

    Args:
        year: Fiscal year of interest (e.g., 2013).
        valuation_method_id: Numeric ID representing the valuation method (e.g., 1 for FIFO).
        category_id: Numeric ID for the inventory category (e.g., 1 for merchandise).

    Returns:
        The net inventory amount (integer, dollars) for the requested combination.
    """
    return get_net_inventory_amount(year, valuation_method_id, category_id)


@make_tool
def compute_percentage_change_tool(original_value: float, new_value: float) -> float:
    """Compute the percentage change from *original_value* to *new_value*.

    Args:
        original_value: The starting figure.
        new_value: The ending figure.

    Returns:
        The percentage change expressed as a positive or negative float.
    """
    return compute_percentage_change(original_value, new_value)


# --- Distractor -------------------------------------------------------------

@make_tool
def get_random_inventory_amount_tool(year: int) -> int:
    """Return a random NET inventory balance for the supplied fiscal year.

    This helper is intentionally *not* required for the optimal solution path.

    Args:
        year: Fiscal year for which to fetch a random amount.

    Returns:
        A randomly chosen net inventory amount for that year.
    """
    return get_random_inventory_amount(year)

###############################################################################
# Agent factory
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Assemble and return a ToolCallingAgent wired with the finance tools."""

    tools = [
        list_valuation_methods_tool,
        get_valuation_method_id_tool,
        list_inventory_categories_tool,
        get_inventory_category_id_tool,
        get_net_inventory_amount_tool,
        compute_percentage_change_tool,
        # Distractor – deliberately last
        get_random_inventory_amount_tool,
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
# CLI entry-point
###############################################################################


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the inventory-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="Path to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL, if any")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = _build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    verbose_payload = {
        "output": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
