import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as _tool

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from our *augmented* toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_category_names,
    list_category_names_by_type,
    get_category_type,
    get_yearly_expenditure,
    get_second_generation_leasing_costs,
    get_other_deferred_leasing_costs,
    sum_yearly_expenditures_by_type,
    calculate_percentage,
)

# =============================================================================
# 1.  Wrap each helper with the @tool decorator so the LLM can invoke it.
#     Docstrings **must** follow Google-style so that *smolagents* can parse
#     them into JSON-schemas.
# =============================================================================


@_tool
def list_all_category_names_tool() -> List[str]:
    """Return every expenditure-category name held in the database.

    Returns:
        List[str]: Alphabetically-sorted list of category names.
    """
    return list_all_category_names()


@_tool
def list_category_names_by_type_tool(category_type: str) -> List[str]:
    """Return the category names that share a *category_type*.

    Args:
        category_type (str): A discriminator such as ``"second_generation"``
            or ``"deferred_leasing"``.

    Returns:
        List[str]: Alphabetically-sorted list of category names belonging to
        the supplied type.
    """
    return list_category_names_by_type(category_type)


@_tool
def get_category_type_tool(category_name: str) -> str:
    """Return the *category_type* for a single category name.

    Args:
        category_name (str): Exact expenditure-category label, e.g.
            ``"building_improvements"``.

    Returns:
        str: The broader type that the category belongs to (e.g.
        ``"second_generation"``).
    """
    return get_category_type(category_name)


@_tool
def get_yearly_expenditure_tool(year: int, category_name: str) -> int:
    """Fetch the dollar amount (in thousands) for *(year, category)*.

    Args:
        year (int): Fiscal year (e.g. ``2015``).
        category_name (str): Exact expenditure-category name.

    Returns:
        int: Amount expressed in **thousands of USD**.
    """
    return get_yearly_expenditure(year, category_name)


@_tool
def get_second_generation_leasing_costs_tool(year: int) -> int:
    """Return *second-generation leasing costs* for a fiscal year.

    Args:
        year (int): Fiscal year (e.g. ``2015``).

    Returns:
        int: Amount in thousands of USD.
    """
    return get_second_generation_leasing_costs(year)


@_tool
def get_other_deferred_leasing_costs_tool(year: int) -> int:
    """Return *other deferred leasing costs* for a fiscal year.

    Args:
        year (int): Fiscal year (e.g. ``2015``).

    Returns:
        int: Amount in thousands of USD.
    """
    return get_other_deferred_leasing_costs(year)


@_tool
def sum_yearly_expenditures_by_type_tool(year: int, category_type: str) -> int:
    """Sum all expenditures whose *category_type* matches the argument.

    Args:
        year (int): Fiscal year (e.g. ``2015``).
        category_type (str): Discriminator such as ``"second_generation"``.

    Returns:
        int: Total amount in thousands of USD.
    """
    return sum_yearly_expenditures_by_type(year, category_type)


@_tool
def calculate_percentage_tool(part: float, whole: float) -> str:
    """Express *part* as a percentage of *whole*.

    Args:
        part (float): Numerator value.
        whole (float): Denominator value (must be non-zero).

    Returns:
        str: Percentage rounded to one decimal and suffixed with ``"%"``.
    """
    return calculate_percentage(part, whole)


# =============================================================================
# 2.  Helper for constructing the ToolCallingAgent wired with these tools.
# =============================================================================

def build_agent(
    model_name: str,
    api_key: Optional[str],
    api_base: Optional[str],
    max_steps: int = 12,
) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent.

    Args:
        model_name (str): Chat-model identifier (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key (Optional[str]): Provider API key if required.
        api_base (Optional[str]): Alternative API URL (pass ``None`` for
            default).
        max_steps (int, optional): Hard cap on thought/tool-use cycles. Defaults
            to ``12``.

    Returns:
        ToolCallingAgent: Ready-to-run agent instance.
    """

    toolset = [
        list_all_category_names_tool,
        list_category_names_by_type_tool,
        get_category_type_tool,
        get_yearly_expenditure_tool,
        get_second_generation_leasing_costs_tool,
        get_other_deferred_leasing_costs_tool,
        sum_yearly_expenditures_by_type_tool,
        calculate_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=max_steps,
        verbosity_level=1,  # minimal logging
        return_full_result=True,
    )


# =============================================================================
# 3.  CLI entry point – run the agent & persist the outputs.
# =============================================================================

def _serialise_messages(messages: List[Any]) -> List[str]:
    """Convert chat messages to strings so they serialise into JSON."""
    return [str(m) for m in messages]


def main() -> None:  # noqa: D401
    """Run the tool-calling agent on the provided system prompt."""

    parser = argparse.ArgumentParser(description="Financial-expenditure QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where ONLY the final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt text
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = str(run_result.output).strip()

    # 3️⃣  Persist outputs so that the evaluation harness can inspect them
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "final_answer": final_answer,
        "messages": _serialise_messages(run_result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()