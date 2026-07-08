import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependencies provided by the evaluation environment
# ---------------------------------------------------------------------------
from smolagents.models import OpenAIModel
from smolagents.tools import tool as _make_tool
from smolagents import ToolCallingAgent

# ---------------------------------------------------------------------------
# Domain-specific helper functions (the "real" logic lives here)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_financial_items as _list_financial_items,
    get_item_id as _get_item_id,
    list_years_for_item as _list_years_for_item,
    get_financial_amount as _get_financial_amount,
    calculate_percentage_change as _calculate_percentage_change,
    list_rd_departments as _list_rd_departments,  # purely a distractor
)

# ---------------------------------------------------------------------------
# Thin wrappers that expose the helper functions as LLM-callable *tools*
# Each wrapper **must** contain Google-style docstrings with explicit argument
# descriptions so that *smolagents* can auto-generate JSON schemas.
# ---------------------------------------------------------------------------


@_make_tool
def list_financial_items_tool() -> List[str]:
    """Return all financial item names stored in the corporate database.

    Returns:
        List[str]: A list containing every line-item name (e.g. "Revenue", "R&D Expense").
    """
    return _list_financial_items()


@_make_tool
def get_item_id_tool(item_name: str) -> int:
    """Map a human-friendly *item_name* to its internal numeric identifier.

    Args:
        item_name (str): The exact financial line-item name (case-sensitive).

    Returns:
        int: The database ID associated with *item_name*.
    """
    return _get_item_id(item_name)


@_make_tool
def list_years_for_item_tool(item_name: str) -> List[int]:
    """List the fiscal years for which data exist for *item_name*.

    Args:
        item_name (str): Financial line-item to inspect (e.g. "R&D Expense").

    Returns:
        List[int]: Sorted list of years (YYYY) that contain data for the item.
    """
    return _list_years_for_item(item_name)


@_make_tool
def get_financial_amount_tool(item_name: str, year: int, currency: str = "USD") -> float:
    """Retrieve the reported amount for *item_name* in *year*.

    Args:
        item_name (str): Financial line-item (e.g. "R&D Expense").
        year (int): Fiscal year of interest (e.g. 2015).
        currency (str, optional): Desired currency; currently only "USD" is supported.

    Returns:
        float: The amount expressed in **millions** of the requested currency.
    """
    return _get_financial_amount(item_name, year, currency=currency)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage change between two numeric values.

    Args:
        old_value (float): Baseline figure (denominator in the calculation).
        new_value (float): New figure whose change is measured relative to *old_value*.

    Returns:
        float: Percentage change – positive for increases, negative for decreases.
    """
    return _calculate_percentage_change(old_value, new_value)


# A harmless distraction – not needed for the optimal solution
@_make_tool
def list_rd_departments_tool() -> List[str]:
    """Return the names of all R&D sub-departments.

    Returns:
        List[str]: Department names (purely informational for this task).
    """
    return _list_rd_departments()


# ---------------------------------------------------------------------------
# Helper that wires up the *smolagents* ToolCallingAgent with our tools
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent with all finance tools pre-registered.

    Args:
        model_name (str, optional): OpenAI chat-model to use.
        api_key (str, optional): OpenAI API key.
        api_base (str, optional): Custom OpenAI API base URL (if any).

    Returns:
        ToolCallingAgent: Configured agent ready for execution.
    """

    tool_objects = [
        list_financial_items_tool,
        get_item_id_tool,
        list_years_for_item_tool,
        get_financial_amount_tool,
        calculate_percentage_change_tool,
        list_rd_departments_tool,  # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,  # emit detailed reasoning traces
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point used by the evaluation harness
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # The `messages` attribute may contain objects that are not JSON-serialisable;
    # convert them to strings for safe dumping.
    verbose_payload = {
        "output": final_answer,
        "messages": [str(m) for m in getattr(result, "messages", [])],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()