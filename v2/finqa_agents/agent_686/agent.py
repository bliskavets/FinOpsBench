import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# smolagents imports (LLM runner + tool wrapper)                              
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – evaluation env is expected to have smolagents
    raise ImportError(
        "The 'smolagents' package is required for agent execution but is not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from our *augmented* toolset        
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_closed_acquisitions,
    get_acquisition_id,
    list_allocation_line_items,
    get_line_item_amount,
    filter_line_items_by_category,
    list_line_item_categories,
    get_random_acquisition_summary,
    calculate_percentage,
)

###############################################################################
# Tool wrappers – every function below is decorated with @make_tool so that  #
# the JSON schema expected by smolagents / OpenAI is produced automatically.  #
###############################################################################

@make_tool
def list_all_closed_acquisitions_tool() -> List[Dict[str, Any]]:
    """Return every closed acquisition.

    Returns:
        A list where each element is a dictionary with the keys
        `id`, `acquirer`, `target`, and `announcement_date`.
    """
    return list_all_closed_acquisitions()


@make_tool
def get_acquisition_id_tool(acquirer_name: str, target_name: str) -> int:
    """Return the *acquisition id* that matches the provided company names.

    Args:
        acquirer_name: The exact (case-insensitive) name of the acquiring company.
        target_name:   The exact (case-insensitive) name of the target company.

    Returns:
        The integer `id` representing the acquisition in the database.
    """
    return get_acquisition_id(acquirer_name, target_name)


@make_tool
def list_allocation_line_items_tool(acquisition_id: int) -> Dict[str, float]:
    """Return **all** purchase-price allocation line-items for a deal.

    Args:
        acquisition_id: The numeric id obtained from `get_acquisition_id_tool`.

    Returns:
        A dictionary that maps each `line_item` string to its `amount_thousands` (float).
    """
    return list_allocation_line_items(acquisition_id)


@make_tool
def get_line_item_amount_tool(acquisition_id: int, line_item_key: str) -> float:
    """Fetch a single line-item amount (in thousands of USD).

    Args:
        acquisition_id: The id of the acquisition.
        line_item_key:  The line-item label, e.g. "goodwill" or "total_purchase_allocation".

    Returns:
        The numeric value (float) expressed in thousands of dollars.
    """
    return get_line_item_amount(acquisition_id, line_item_key)


@make_tool
def filter_line_items_by_category_tool(acquisition_id: int, category: str) -> Dict[str, float]:
    """Return line-items belonging to a given *category* for a deal.

    Args:
        acquisition_id: The id of the acquisition.
        category:       Category label, e.g. "intangible_assets" or "liabilities".

    Returns:
        A mapping from `line_item` to `amount_thousands` for every matching row.
    """
    return filter_line_items_by_category(acquisition_id, category)


@make_tool
def list_line_item_categories_tool() -> List[str]:
    """Return all distinct line-item categories.

    Returns:
        A list of category names present in the lookup table.
    """
    return list_line_item_categories()


@make_tool
def get_random_acquisition_summary_tool() -> Dict[str, Any]:
    """Return a random acquisition summary (primarily a decoy).

    Returns:
        A dictionary containing keys `id`, `acquirer`, `target`, and
        `total_purchase_allocation_thousands` for a randomly selected deal.
    """
    return get_random_acquisition_summary()


@make_tool
def calculate_percentage_tool(numerator: float, denominator: float, round_to_int: bool = True) -> str:
    """Compute `numerator` as a percentage of `denominator`.

    Args:
        numerator:     The part value.
        denominator:   The whole value.
        round_to_int:  If *True*, round to the nearest whole percent (default).

    Returns:
        A string representation of the percentage (e.g., "57%" or "57.14%").
    """
    return calculate_percentage(numerator, denominator, round_to_int)


###############################################################################
# Agent construction                                                         #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to all exposed tools.

    Args:
        model_name: The chat-model identifier (e.g., "gpt-3.5-turbo-0613").
        api_key:    OpenAI API key.
        api_base:   Optional custom API base URL.

    Returns:
        A configured `ToolCallingAgent` instance.
    """
    # Collection of @make_tool-decorated callables
    tools = [
        list_all_closed_acquisitions_tool,
        get_acquisition_id_tool,
        list_allocation_line_items_tool,
        get_line_item_amount_tool,
        filter_line_items_by_category_tool,
        list_line_item_categories_tool,
        get_random_acquisition_summary_tool,
        calculate_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,          # ample breathing room
        verbosity_level=2,     # include chain-of-thought + tool calls
        return_full_result=True,
    )


###############################################################################
# CLI entry-point                                                            #
###############################################################################

def main() -> None:  # noqa: D401 – simple script
    """Run the agent on the given system prompt and persist its answer & trace."""

    parser = argparse.ArgumentParser(description="Execute the financial analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model ID to use.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (or env var fallback).")
    parser.add_argument("--api_base", default=None, help="Optional OpenAI API base URL.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store reasoning + tool history.")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)  # returns an AgentResult

    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist results
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [m.as_dict() if hasattr(m, "as_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()