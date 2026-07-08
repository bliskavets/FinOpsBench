import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – will be available in eval env
    raise ImportError(
        "The 'smolagents' package must be installed in the runtime environment."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific toolkit (imports from our project)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_item_categories,
    list_items_in_category,
    search_accounting_items,
    get_item_balance,
    list_available_dates,
    compute_percentage,
    get_previous_year_balance,
)

###############################################################################
# Tool wrappers exposed to the LLM agent
###############################################################################


@make_tool
def list_item_categories_tool() -> List[str]:
    """Return every *high-level* accounting category present in the database.

    Returns:
        A list of category names (strings) sorted alphabetically.
    """
    return list_item_categories()


@make_tool
def list_items_in_category_tool(category_name: str) -> List[Dict]:
    """List all accounting items that belong to a given category.

    Args:
        category_name: The exact name of the category (e.g. "tax_liabilities").

    Returns:
        A list where each element is a dict with keys ``code`` and ``description``.
    """
    return list_items_in_category(category_name)


@make_tool
def search_accounting_items_tool(keyword: str) -> List[Dict]:
    """Fuzzy-search accounting *descriptions* for a keyword (case-insensitive).

    Args:
        keyword: Sub-string to match against item descriptions (e.g. "goodwill").

    Returns:
        A list of matching items (dicts with ``code`` and ``description``).
    """
    return search_accounting_items(keyword)


@make_tool
def get_item_balance_tool(item_code: str, as_of_date: str) -> float:
    """Fetch the monetary amount (in millions) for one item on one date.

    Args:
        item_code: Technical code of the accounting item (e.g. "sg_and_a_expenses").
        as_of_date: ISO date string ``YYYY-MM-DD`` specifying the balance date.

    Returns:
        The amount in *millions* of the stated currency (usually USD).
    """
    return get_item_balance(item_code, as_of_date)


@make_tool
def list_available_dates_tool(item_code: str) -> List[str]:
    """List all dates that have balances for a specific accounting item.

    Args:
        item_code: Technical code of the accounting item.

    Returns:
        A chronologically sorted list of ISO date strings for which balances exist.
    """
    return list_available_dates(item_code)


@make_tool
def compute_percentage_tool(numerator: float, denominator: float, precision: int = 0) -> str:
    """Compute ``numerator / denominator`` expressed as a percentage string.

    Args:
        numerator: The part value.
        denominator: The whole value (must not be zero).
        precision: Number of decimal places to keep (default 0 → whole number).

    Returns:
        A percentage string such as ``"18%"`` or ``"18.25%"``.
    """
    return compute_percentage(numerator, denominator, precision)


@make_tool
def get_previous_year_balance_tool(item_code: str, as_of_date: str) -> float:
    """Return the previous calendar year's balance for an item (decoy helper).

    Args:
        item_code: Technical code of the accounting item.
        as_of_date: Reference date in ISO format (YYYY-MM-DD).

    Returns:
        The amount (in millions) for the same month-day one year earlier.
    """
    return get_previous_year_balance(item_code, as_of_date)


# Bundle tool objects for registration in the agent
_TOOL_OBJECTS = [
    list_item_categories_tool,
    list_items_in_category_tool,
    search_accounting_items_tool,
    get_item_balance_tool,
    list_available_dates_tool,
    compute_percentage_tool,
    get_previous_year_balance_tool,
]


# ---------------------------------------------------------------------------
# Helper: build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct a smolagents ToolCallingAgent wired with our tool wrappers.

    Args:
        model_name: Chat-model identifier (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key: Provider API key (propagated to smolagents).
        api_base: Optional non-default API base URL.

    Returns:
        An initialised ``ToolCallingAgent`` ready for inference.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=_TOOL_OBJECTS,
        model=model,
        max_steps=12,  # generous cap
        verbosity_level=10,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the tool-enabled LLM agent on the finance task.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional base URL for the API provider")
    parser.add_argument("--output", required=True, help="File where the agent's *final* answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file storing the agent's reasoning trace")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")

    verbose_payload = {
        "output": result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
