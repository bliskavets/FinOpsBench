import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – expected in evaluation env
    raise ImportError(
        "The 'smolagents' package is required to run this agent (pip install smolagents)."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific low-level functions (imported from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_location_ids_by_city,
    list_purchase_ids_by_location,
    search_purchase_ids_by_description,
    get_purchase_total_price_mn,
    find_category_ids_by_keyword,
    get_allocation_for_purchase_and_category,
    list_allocations_for_purchase,
    average_allocation_across_all_purchases,
    sum_allocations_by_group,
)

# ---------------------------------------------------------------------------
# 1️⃣  Wrap raw functions as *smolagents* Tools.
#     Each docstring **must** contain Args / Returns so the library can
#     auto-derive JSON schemas.
# ---------------------------------------------------------------------------


@make_tool
def find_location_ids_by_city_tool(city_keyword: str) -> List[int]:
    """Return **location_id** values whose *city* contains the keyword.

    Args:
        city_keyword (str): Case-insensitive substring to search inside the
            `city` column (e.g., "houston").

    Returns:
        List[int]: Zero or more *location_id* integers that match the search
            criterion.
    """

    return find_location_ids_by_city(city_keyword)


@make_tool
def list_purchase_ids_by_location_tool(location_id: int) -> List[int]:
    """List all purchase identifiers that took place at a given location.

    Args:
        location_id (int): The **location_id** obtained from
            `find_location_ids_by_city_tool` or another lookup.

    Returns:
        List[int]: A list of *purchase_id* integers associated with the
            supplied location.  The list may be empty.
    """

    return list_purchase_ids_by_location(location_id)


@make_tool
def search_purchase_ids_by_description_tool(keyword: str) -> List[int]:
    """Search free-text purchase descriptions for a keyword.

    Args:
        keyword (str): Case-insensitive substring to look for in the
            `description` column (e.g., "container storage").

    Returns:
        List[int]: Purchase IDs whose description contains the keyword.
    """

    return search_purchase_ids_by_description(keyword)


@make_tool
def get_purchase_total_price_mn_tool(purchase_id: int) -> float:
    """Retrieve the *total purchase price* for a deal.

    Args:
        purchase_id (int): Identifier for the target purchase.

    Returns:
        float: Total price expressed in **millions of USD**.
    """

    return get_purchase_total_price_mn(purchase_id)


@make_tool
def find_category_ids_by_keyword_tool(keyword: str) -> List[int]:
    """Find allocation category identifiers whose name matches a keyword.

    Args:
        keyword (str): Case-insensitive substring (e.g., "in-service real estate").

    Returns:
        List[int]: Matching *category_id* values (may be empty).
    """

    return find_category_ids_by_keyword(keyword)


@make_tool
def get_allocation_for_purchase_and_category_tool(purchase_id: int, category_id: int) -> float:
    """Return the allocation amount for a (purchase, category) pair.

    Args:
        purchase_id (int): The deal's identifier.
        category_id (int): The allocation category identifier.

    Returns:
        float: Amount allocated to that category, in **millions of USD**.
    """

    return get_allocation_for_purchase_and_category(purchase_id, category_id)


@make_tool
def list_allocations_for_purchase_tool(purchase_id: int) -> List[Tuple[str, float]]:
    """List every allocation row for a purchase.

    Args:
        purchase_id (int): Identifier for the purchase.

    Returns:
        List[Tuple[str, float]]: Tuples of `(category_name, amount_mn)` for the
            specified purchase.
    """

    return list_allocations_for_purchase(purchase_id)


@make_tool
def average_allocation_across_all_purchases_tool(category_keyword: str) -> Optional[float]:
    """Compute the average allocation for a category across all deals.

    Args:
        category_keyword (str): Case-insensitive substring of the category name.

    Returns:
        Optional[float]: Average allocation (millions USD) or *None* if no rows
            match.
    """

    return average_allocation_across_all_purchases(category_keyword)


@make_tool
def sum_allocations_by_group_tool(purchase_id: int, category_group: str) -> float:
    """Sum allocations that belong to a given *category_group* for a purchase.

    Args:
        purchase_id (int): The purchase identifier.
        category_group (str): Category group name (e.g., "tangible").

    Returns:
        float: Total of allocations in the specified group (millions USD).
    """

    return sum_allocations_by_group(purchase_id, category_group)


# All wrapped tools made available to the agent
TOOLS = [
    find_location_ids_by_city_tool,
    list_purchase_ids_by_location_tool,
    search_purchase_ids_by_description_tool,
    get_purchase_total_price_mn_tool,
    find_category_ids_by_keyword_tool,
    get_allocation_for_purchase_and_category_tool,
    list_allocations_for_purchase_tool,
    average_allocation_across_all_purchases_tool,
    sum_allocations_by_group_tool,
]

# ---------------------------------------------------------------------------
# 2️⃣  Construct the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to our finance-domain tools.

    Args:
        model_name (str): The chat-model name (e.g., "gpt-3.5-turbo-0613").
        api_key (Optional[str]): API key for the model provider.
        api_base (Optional[str]): Custom API base URL (if any).

    Returns:
        ToolCallingAgent: Configured agent ready for `run()`.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,        # generous budget for this task
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# 3️⃣  Command-line entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Run the synthetic-finance tool-calling agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where ONLY the agent's final answer is written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model ID to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL, if any")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")
    verbose_payload = {
        "output": final_answer,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
