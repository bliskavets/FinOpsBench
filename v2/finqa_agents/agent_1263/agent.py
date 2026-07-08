import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

from smolagents import Tool, ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as make_tool

# ---------------------------------------------------------------------------
# Domain-specific logic imported from the augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_fiscal_years,
    get_component_amount,
    compute_difference,
    get_all_components,
    get_interest_expense,       # distractor
    get_total_tax_adjustments,  # distractor
)

# ---------------------------------------------------------------------------
# Wrap each callable so smolagents can expose it to the LLM
# ---------------------------------------------------------------------------

@make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return a sorted list of fiscal years that have any tax-benefit data.

    Returns:
        List[int]: Sorted list of fiscal years available in the database.
    """
    return list_fiscal_years()


@make_tool
def get_component_amount_tool(year: int, component: str) -> float:
    """Fetch the amount (in millions) for a single reconciliation component.

    Args:
        year (int): Fiscal year of interest, e.g. ``2007``.
        component (str): Component name, e.g. ``"ending_balance"``.

    Returns:
        float: Amount in millions of USD for the requested component.
    """
    return get_component_amount(year, component)


@make_tool
def compute_difference_tool(start_balance: float, end_balance: float) -> float:
    """Compute ``end_balance − start_balance`` (in millions).

    Args:
        start_balance (float): Beginning balance (e.g. ``21.3``).
        end_balance (float): Ending balance (e.g. ``18.7``).

    Returns:
        float: Net change (positive means increase, negative means decrease).
    """
    return compute_difference(start_balance, end_balance)


@make_tool
def get_all_components_tool(year: int) -> Dict[str, float]:
    """Return a mapping of *all* reconciliation components for a given year.

    Args:
        year (int): Fiscal year to inspect.

    Returns:
        Dict[str, float]: Mapping from component name to amount (millions).
    """
    return get_all_components(year)


# -- Distractor tools -------------------------------------------------------
@make_tool
def get_interest_expense_tool(year: int) -> float:
    """Return the interest expense related to unrecognized tax benefits.

    Args:
        year (int): Fiscal year.

    Returns:
        float: Interest expense in millions (not required for this task).
    """
    return get_interest_expense(year)


@make_tool
def get_total_tax_adjustments_tool(year: int) -> float:
    """Return miscellaneous tax adjustments recorded in the year.

    Args:
        year (int): Fiscal year.

    Returns:
        float: Sum of miscellaneous tax adjustments (millions).
    """
    return get_total_tax_adjustments(year)


# ---------------------------------------------------------------------------
# Agent builder
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a ToolCallingAgent wired to the above tools."""

    tool_objs: List[Tool] = [
        list_fiscal_years_tool,
        get_component_amount_tool,
        compute_difference_tool,
        get_all_components_tool,
        get_interest_expense_tool,      # distractor
        get_total_tax_adjustments_tool, # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool usage.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning and tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and invoke agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    chat_result = agent.run(system_prompt)
    final_answer: str = str(chat_result.output).strip()

    # 3️⃣  Persist results
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [str(m) for m in chat_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()