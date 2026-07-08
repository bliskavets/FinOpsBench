import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – the evaluation harness will have smolagents
    raise ImportError(
        "The `smolagents` package is required to run the agent. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (imported from the augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_categories,
    get_items_in_category,
    search_expense_items,
    get_expense_value,
    compute_ratio_between_items,
    get_cash_flow_value,
)

###############################################################################
#   Wrap every domain helper inside a SmolAgents Tool so that the LLM can     #
#   invoke them through the ToolCallingAgent interface.                       #
###############################################################################


@_tool
def list_all_categories_tool() -> List[str]:
    """Return every distinct expense *category* present in the database.

    Returns:
        A list of unique category names (strings) sorted alphabetically.
    """

    return list_all_categories()


@_tool
def get_items_in_category_tool(category: str) -> List[str]:
    """List all expense items that belong to a particular *category*.

    Args:
        category: The name of the category to inspect (case-insensitive).

    Returns:
        A list of expense-item names that are tagged with *category*.
    """

    return get_items_in_category(category)


@_tool
def search_expense_items_tool(keyword: str) -> List[str]:
    """Search for expense items whose names contain *keyword* (case-insensitive).

    Args:
        keyword: Sub-string to look for inside each expense-item name.

    Returns:
        A list of matching expense-item names.
    """

    return search_expense_items(keyword)


@_tool
def get_expense_value_tool(item_name: str, year: int) -> float:
    """Fetch the numeric value (in millions USD) for *item_name* in *year*.

    Args:
        item_name: Exact name of the expense item whose value is requested.
        year:      Fiscal year (e.g., 2015).

    Returns:
        The recorded numeric value (signed) expressed in millions of USD.
    """

    return get_expense_value(item_name, year)


@_tool
def compute_ratio_between_items_tool(
    numerator_item: str,
    denominator_item: str,
    year: int,
    absolute_denominator: bool = True,
) -> float:
    """Compute *numerator_item / denominator_item* for a given *year*.

    Args:
        numerator_item:      Expense item to use as the numerator.
        denominator_item:    Expense item to use as the denominator.
        year:                Fiscal year for which the ratio is calculated.
        absolute_denominator: If ``True`` (default) the denominator's absolute
                              value is used – helpful when the denominator is
                              recorded as a negative number.

    Returns:
        The calculated ratio as a floating-point number.
    """

    return compute_ratio_between_items(numerator_item, denominator_item, year, absolute_denominator)


@_tool
def get_cash_flow_value_tool(line_item: str, year: int) -> float:
    """Retrieve the cash-flow figure for *line_item* in *year* (likely irrelevant).

    Args:
        line_item: Name of the cash-flow line (e.g., "net cash from operating activities").
        year:      Fiscal year of interest.

    Returns:
        The numeric cash-flow amount in millions USD.
    """

    value = get_cash_flow_value(line_item, year)
    if value is None:
        raise ValueError(f"No cash-flow data for '{line_item}' in {year}.")
    return value


# List of Tool objects exposed to the LLM agent
TOOLS_FOR_AGENT = [
    list_all_categories_tool,
    get_items_in_category_tool,
    search_expense_items_tool,
    get_expense_value_tool,
    compute_ratio_between_items_tool,
    get_cash_flow_value_tool,  # intentional distraction
]

# ---------------------------------------------------------------------------
# Helper to build the ToolCallingAgent instance
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a SmolAgents *ToolCallingAgent* wired to our tools.

    Args:
        model_name: OpenAI chat-model name (e.g., "gpt-3.5-turbo-0613").
        api_key:    OpenAI API key (uses env var if *None*).
        api_base:   Optional alternative API base URL.

    Returns:
        A configured ``ToolCallingAgent`` instance ready to run.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=TOOLS_FOR_AGENT,
        model=model,
        max_steps=10,  # more than enough for this task
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# Command-line entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the tool-calling LLM agent on the synthetic finance scenario.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be stored")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning steps & tool calls",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (falls back to env var if omitted)")
    parser.add_argument("--api_base", default=None, help="Optional alternative OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt provided by the evaluation harness
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build the agent and run it
    agent: ToolCallingAgent = build_agent(
        model_name=args.model_name, api_key=args.api_key, api_base=args.api_base
    )

    agent_result = agent.run(system_prompt)
    final_answer: str = str(agent_result.output).strip()

    # 3️⃣  Persist outputs for the grader
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
