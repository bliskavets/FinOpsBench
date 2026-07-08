import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as make_tool

# ---------------------------------------------------------------------------
# Domain helpers that actually touch the SQLite DB
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_segments,
    get_expense_for_segment,
    get_category_total,
    calculate_percentage_decrease,
    sum_numbers,
    get_marketing_expense,
    get_asset_contract_actions_total,
)

# ---------------------------------------------------------------------------
# Tool wrappers – every argument **must** be documented for smolagents to
# auto-generate a JSON schema.  "Args:" + bullet list is the expected format.
# ---------------------------------------------------------------------------


@make_tool
def list_all_segments_tool() -> List[str]:
    """Return a list with the names of all business segments stored in the
    database.

    Returns:
        List[str]: A list containing the human-readable segment names.
    """

    return list_all_segments()


@make_tool
def get_expense_for_segment_tool(year: int, segment_name: str, category: str) -> float:
    """Fetch the booked expense for an individual segment / category.

    Args:
        year (int): Fiscal year to query (e.g., 2015).
        segment_name (str): Exact segment name as returned by
            ``list_all_segments_tool``.
        category (str): Expense category to filter by – case-insensitive
            match (e.g., "Severance and Other Benefits").

    Returns:
        float: The amount recorded for that (year, segment, category).  If no
        row exists the underlying helper returns ``0.0``.
    """

    return get_expense_for_segment(year, segment_name, category)


@make_tool
def get_category_total_tool(year: int, category: str) -> float:
    """Return the company-wide total for a given category in a fiscal year.

    Args:
        year (int): Fiscal year to aggregate (e.g., 2016).
        category (str): Expense category (case-insensitive).

    Returns:
        float: Sum of all segment amounts that match the criteria.
    """

    return get_category_total(year, category)


@make_tool
def calculate_percentage_decrease_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage decrease from ``old_value`` to ``new_value``.

    Args:
        old_value (float): Baseline numeric value (must be non-zero).
        new_value (float): New numeric value to compare against the baseline.

    Returns:
        float: Percentage decrease rounded to two decimal places.  A positive
        result means the value went down.
    """

    return calculate_percentage_decrease(old_value, new_value)


@make_tool
def sum_numbers_tool(numbers: List[float]) -> float:
    """Return the arithmetic sum of the input list.

    Args:
        numbers (List[float]): A list containing numeric values.

    Returns:
        float: The sum of the list elements.
    """

    return sum_numbers(numbers)


# ---------------------------------------------------------------------------
# Distraction / auxiliary tools – correctly documented as well
# ---------------------------------------------------------------------------


@make_tool
def get_marketing_expense_tool(year: int) -> float:
    """Return the company-wide *marketing* expense for a fiscal year.  This
    figure is *irrelevant* to the severance question but is exposed to make
    the environment richer.

    Args:
        year (int): Fiscal year (e.g., 2016).

    Returns:
        float: Marketing expense amount for the specified year.
    """

    return get_marketing_expense(year)


@make_tool
def get_asset_contract_actions_total_tool(year: int) -> float:
    """Return the total booked under the category "Asset and Contract Actions".

    Args:
        year (int): Fiscal year (e.g., 2015).

    Returns:
        float: Amount recorded for asset & contract actions that year.
    """

    return get_asset_contract_actions_total(year)


# ---------------------------------------------------------------------------
# Helper – construct the ToolCallingAgent with all wrapped tools
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a smolagents ``ToolCallingAgent`` wired to the
    financial-domain tools.

    Args:
        model_name (str): Huggingface / OpenAI chat-model identifier.
        api_key (Optional[str]): API key for the upstream model provider.
        api_base (Optional[str]): Optional custom API base URL.

    Returns:
        ToolCallingAgent: Configured agent capable of calling the wrapped
        tools and reasoning over their outputs.
    """

    tools = [
        list_all_segments_tool,
        get_expense_for_segment_tool,
        get_category_total_tool,
        calculate_percentage_decrease_tool,
        sum_numbers_tool,
        get_marketing_expense_tool,
        get_asset_contract_actions_total_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,  # keep a detailed trace for debugging
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the agent on the provided system prompt and save both the concise
    answer and the verbose reasoning trace to disk."""

    parser = argparse.ArgumentParser(description="Execute the severance-expense QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file containing the agent's reasoning & tool-call transcript",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use via OpenAI API")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env var fallback is also fine)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL, if any")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & execute agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    trace_payload = {
        "answer": final_answer,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(trace_payload, indent=2))


if __name__ == "__main__":
    main()
