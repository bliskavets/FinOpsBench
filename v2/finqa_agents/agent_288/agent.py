import argparse
import json
from pathlib import Path
from typing import List, Optional, Dict, Any

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific primitive functions coming from our *augmented* toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_categories,
    list_items_in_category,
    search_financial_item,
    get_item_amount,
    compute_percentage,
    sum_category_amount,
)

###############################################################################
# 1.  Wrap every primitive with the `@tool` decorator so smolagents can build
#     a JSON schema for function-calling.
###############################################################################

@_make_tool
def list_categories_tool() -> List[str]:
    """Return every top-level financial category stored in the DB.

    Returns:
        List[str]: Alphabetically-sorted category names.
    """
    return list_categories()


@_make_tool
def list_items_in_category_tool(category_name: str) -> List[str]:
    """List canonical item names that belong to *category_name* (case-insensitive).

    Args:
        category_name (str): Category to inspect.

    Returns:
        List[str]: Sorted canonical item names.
    """
    return list_items_in_category(category_name)


@_make_tool
def search_financial_item_tool(keyword: str) -> List[str]:
    """Keyword search across canonical names *and* aliases.

    Args:
        keyword (str): Term to search (case-insensitive).

    Returns:
        List[str]: Matching canonical item names sorted alphabetically.
    """
    return search_financial_item(keyword)


@_make_tool
def get_item_amount_tool(item_name: str) -> float:
    """Return the monetary amount (in millions USD) for *item_name*.

    Args:
        item_name (str): Exact canonical item name (case-sensitive).

    Returns:
        float: Amount in millions of USD.
    """
    return get_item_amount(item_name)


@_make_tool
def compute_percentage_tool(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Compute *numerator/denominator* as a percentage string.

    Args:
        numerator (float): Numerator.
        denominator (float): Denominator (non-zero).
        decimals (int, optional): Decimal places. Defaults to 1.

    Returns:
        str: Formatted percentage (e.g. "6.2%").
    """
    return compute_percentage(numerator, denominator, decimals)


@_make_tool
def sum_category_amount_tool(category_name: str) -> float:
    """(Distractor) Sum all item amounts within *category_name*.

    Args:
        category_name (str): Category to aggregate.

    Returns:
        float: Sum of *amount_millions* for that category.
    """
    return sum_category_amount(category_name)


ALL_TOOLS = [
    list_categories_tool,
    list_items_in_category_tool,
    search_financial_item_tool,
    get_item_amount_tool,
    compute_percentage_tool,
    sum_category_amount_tool,  # deliberately included as noise
]

###############################################################################
# 2. Helper to instantiate a ToolCallingAgent
###############################################################################

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to our toolset.

    Args:
        model_name (str): Chat-model identifier (e.g. "gpt-3.5-turbo-0613").
        api_key (Optional[str]): Provider API key.
        api_base (Optional[str]): Custom API base.

    Returns:
        ToolCallingAgent: Ready-to-run agent.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=ALL_TOOLS,
        model=model,
        max_steps=12,
        verbosity_level=0,
        return_full_result=True,
    )
    return agent

###############################################################################
# 3. CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent with smolagents")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key (if required)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning / tool calls")
    args = parser.parse_args()

    # 1️⃣  Build agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    # 2️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 3️⃣  Run agent
    result = agent.run(system_prompt)

    # 4️⃣  Persist final answer (strip to ensure no stray whitespace)
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")

    # 5️⃣  Persist verbose trace – since RunResult currently lacks a .to_dict()
    #     helper, we assemble a simple serialisable payload ourselves.
    verbose_payload: Dict[str, Any] = {
        "output": result.output,
        # fallback to string-conversion if attributes are missing
        "messages": getattr(result, "messages", str(result)),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
