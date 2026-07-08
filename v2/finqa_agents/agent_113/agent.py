import argparse
import json
from pathlib import Path
from typing import List, Optional, Union

from smolagents.models import OpenAIModel  # type: ignore
from smolagents.tools import tool as make_tool  # type: ignore
from smolagents import ToolCallingAgent  # type: ignore

# ---------------------------------------------------------------------------
# Business-domain helpers implemented in `tools_augmented.py`
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_category_amount,
    list_child_categories,
    has_children,
    sum_category_children,
    list_top_level_categories,
    calculate_growth_rate,
    format_percentage,
    random_unrelated_fact,
)

###############################################################################
# 1.  Wrap each helper in a smolagents Tool                                   #
###############################################################################
# NOTE:  smolagents inspects the *Google-style* docstring of every wrapped
# function to build a JSON schema for the LLM.  Each parameter therefore **must**
# be documented explicitly under an "Args:" section – otherwise a
# `DocstringParsingException` is raised at import time.
###############################################################################


@make_tool
def get_category_amount_tool(category: str, year: int) -> Union[int, float]:
    """Fetch a booked amount for a particular category and fiscal year.

    Args:
        category: The line-item name written in snake_case
            (e.g. "research_and_development").
        year: Fiscal year of interest (e.g. 2019).

    Returns:
        The numeric amount recorded for the given *(category, year)* pair.
    """

    return get_category_amount(category, year)


@make_tool
def list_child_categories_tool(parent_category: str) -> List[str]:
    """Return the direct children that roll up to *parent_category*.

    Args:
        parent_category: Name of the parent category whose immediate children
            should be listed (e.g. "research_and_development").

    Returns:
        A list with the names of child categories.  If the supplied category
        has no children, the list is empty.
    """

    return list_child_categories(parent_category)


@make_tool
def has_children_tool(category: str) -> bool:
    """Check whether the specified category has at least one child.

    Args:
        category: Category name to examine.

    Returns:
        ``True`` if *category* possesses direct children; otherwise ``False``.
    """

    return has_children(category)


@make_tool
def sum_category_children_tool(parent_category: str, year: int) -> Union[int, float]:
    """Aggregate the amounts of all direct children for a given year.

    Args:
        parent_category: Parent category whose children will be summed.
        year: Fiscal year to query (e.g. 2019).

    Returns:
        The total of all direct child-category amounts for *year*.
    """

    return sum_category_children(parent_category, year)


@make_tool
def list_top_level_categories_tool() -> List[str]:
    """List every category that has **no** parent (root of the hierarchy).

    Returns:
        An alphabetically sorted list of root-level category names.
    """

    return list_top_level_categories()


@make_tool
def calculate_growth_rate_tool(current_amount: float, previous_amount: float) -> float:
    """Compute the year-over-year growth rate between two numeric values.

    Args:
        current_amount: The amount for the *current* year.
        previous_amount: The amount for the *prior* year.

    Returns:
        Growth expressed as a decimal fraction.  For example, ``-0.075`` means
        –7.5 %.
    """

    return calculate_growth_rate(current_amount, previous_amount)


@make_tool
def format_percentage_tool(value: float) -> str:
    """Convert a decimal growth value into a human-readable percentage string.

    Args:
        value: Growth in decimal form (e.g. ``-0.075``).

    Returns:
        A percentage string with one decimal place and an explicit sign, e.g.
        "-7.5%" or "+3.2%".
    """

    return format_percentage(value)


@make_tool
def random_unrelated_fact_tool() -> str:
    """Return a random, business-sounding fact that is *not* relevant.

    Returns:
        A string containing an irrelevant factoid – provided solely to add
        distraction in the tool set.
    """

    return random_unrelated_fact()


###############################################################################
# 2.  Helper for building the ToolCallingAgent                                #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct a ToolCallingAgent wired up with every available tool.

    Args:
        model_name: The chat-model identifier (e.g. "gpt-3.5-turbo-0613").
        api_key: Provider API key; may be ``None`` if not required.
        api_base: Custom base URL for the API; ``None`` to use the default.

    Returns:
        An instance of ``ToolCallingAgent`` ready for inference.
    """

    tool_objects = [
        get_category_amount_tool,
        list_child_categories_tool,
        has_children_tool,
        sum_category_children_tool,
        list_top_level_categories_tool,
        calculate_growth_rate_tool,
        format_percentage_tool,
        random_unrelated_fact_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # capture reasoning and tool calls
        return_full_result=True,
    )


###############################################################################
# 3.  CLI entry-point                                                         #
###############################################################################

def main() -> None:
    """Entry-point: run the agent and persist both short & verbose outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="Path to store the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="Path to store verbose JSON with reasoning & tool history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if needed)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt text
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and invoke the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣  Persist the plain answer
    Path(args.output).write_text(run_result.output.strip())

    # 4️⃣  Persist a verbose version of the run for debugging
    verbose_payload = {
        "output": run_result.output,
        "messages": getattr(run_result, "messages", None),
        "steps": getattr(run_result, "steps", None),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
