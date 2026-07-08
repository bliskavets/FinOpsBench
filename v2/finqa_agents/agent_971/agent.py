import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# smolagents imports (provided by the evaluation runtime)
# ---------------------------------------------------------------------------
from smolagents.models import OpenAIModel  # type: ignore
from smolagents import ToolCallingAgent   # type: ignore
from smolagents.tools import tool as _make_tool  # type: ignore

# ---------------------------------------------------------------------------
# Domain-specific business-logic functions (augmented tool-set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_categories_containing,
    list_all_categories,
    list_categories_for_year,
    get_category_grouping,
    get_financing_amount,
    get_quarterly_financing_amount,
    get_macro_indicator,
    compute_ratio,
)

###############################################################################
# Wrap the above Python functions in *smolagents* Tool objects                #
###############################################################################

@_make_tool
def find_categories_containing_tool(keyword: str) -> List[str]:
    """Return category names that contain *keyword*.

    Args:
        keyword: Sub-string to search for (case-insensitive).

    Returns:
        A list of category names whose text contains *keyword*.
    """
    return find_categories_containing(keyword)


@_make_tool
def list_all_categories_tool() -> List[str]:
    """List every financing category stored in the database.

    Returns:
        All category names, alphabetically sorted.
    """
    return list_all_categories()


@_make_tool
def list_categories_for_year_tool(year: int) -> List[str]:
    """Return categories that have *annual* records for *year*.

    Args:
        year: Calendar year (e.g., 2008).

    Returns:
        Category names that possess an annual financing record for *year*.
    """
    return list_categories_for_year(year)


@_make_tool
def get_category_grouping_tool(category_name: str) -> str:
    """Return the high-level grouping label for *category_name*.

    Args:
        category_name: Exact category name (e.g., "securities borrowed").

    Returns:
        The grouping string (e.g., "collateralized_financing").
    """
    return get_category_grouping(category_name)


@_make_tool
def get_financing_amount_tool(year: int, category_name: str) -> float:
    """Fetch the *annual* financing amount for a given category and year.

    Args:
        year: Calendar year (e.g., 2008).
        category_name: Exact category name.

    Returns:
        Amount in USD *millions*.
    """
    return get_financing_amount(year, category_name)


@_make_tool
def get_quarterly_financing_amount_tool(year: int, quarter: str, category_name: str) -> float:
    """Return the quarterly financing amount (mostly a distractor).

    Args:
        year: Calendar year (e.g., 2008).
        quarter: One of "Q1", "Q2", "Q3", "Q4".
        category_name: Exact category name.

    Returns:
        Quarterly amount in USD *millions*.
    """
    return get_quarterly_financing_amount(year, quarter, category_name)


@_make_tool
def get_macro_indicator_tool(year: int, indicator_name: str) -> float:
    """Retrieve a macro-economic indicator value (distractor).

    Args:
        year: Calendar year.
        indicator_name: Indicator (e.g., "GDP growth %").

    Returns:
        Indicator value as a float.
    """
    return get_macro_indicator(year, indicator_name)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float, decimal_places: int = 1) -> float:
    """Compute *numerator ÷ denominator* and round.

    Args:
        numerator: Dividend.
        denominator: Divisor.
        decimal_places: Digits after the decimal point in the result (default 1).

    Returns:
        The rounded ratio.
    """
    return compute_ratio(numerator, denominator, decimal_places)

###############################################################################
# Helper to build a ToolCallingAgent                                         #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a *smolagents* ToolCallingAgent instance."""

    tool_objects = [
        find_categories_containing_tool,
        list_all_categories_tool,
        list_categories_for_year_tool,
        get_category_grouping_tool,
        get_financing_amount_tool,
        get_quarterly_financing_amount_tool,
        get_macro_indicator_tool,
        compute_ratio_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=0,  # keep logs concise
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI entry-point                                                            #
###############################################################################

def _json_serialisable(obj: Any) -> Any:
    """Best-effort conversion of *obj* to something JSON-serialisable."""
    try:
        json.dumps(obj)
        return obj
    except TypeError:
        return str(obj)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool-calling support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store the agent's reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build + run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist plain answer
    Path(args.output).write_text(agent_result.output.strip())

    # 4️⃣  Persist verbose trace (tool calls, messages …)
    verbose_payload = {
        "output": agent_result.output,
        "messages": [_json_serialisable(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
