import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.tools import tool as _tool
from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel

# ---------------------------------------------------------------------------
# Domain-specific helpers (imported from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_rent_categories,
    get_category_id,
    list_years_for_category,
    get_rent_amount_by_year_and_category,
    sum_amounts,
    get_misc_financial_metric,
    calculate_average_metric,
)

# ---------------------------------------------------------------------------
# smolagents requires that every argument appearing in the function signature
# is documented in the docstring (Google style or similar).  We therefore use a
# consistent template for *all* wrapped tools to avoid JSON-schema generation
# issues.
# ---------------------------------------------------------------------------

@_tool
def list_rent_categories_tool() -> List[str]:
    """Return the names of all rent categories available in the database.

    Returns:
        List[str]: A list of human-readable rent-category names (e.g. "percentage").
    """
    return list_rent_categories()


@_tool
def get_category_id_tool(category_name: str) -> int:
    """Return the internal numeric identifier for a given category.

    Args:
        category_name (str): The human-readable rent-category name (e.g. "percentage").

    Returns:
        int: The primary-key ID that represents *category_name* inside the database.
    """
    return get_category_id(category_name)


@_tool
def list_years_for_category_tool(category_name: str) -> List[int]:
    """List every fiscal year that has data for *category_name*.

    Args:
        category_name (str): The rent category to inspect.

    Returns:
        List[int]: All fiscal years (sorted) for which data exists for the given category.
    """
    return list_years_for_category(category_name)


@_tool
def get_rent_amount_by_year_and_category_tool(year: int, category_name: str) -> int:
    """Retrieve the amount (in thousands of USD) for a specific year & category.

    Args:
        year (int): Fiscal year of interest (e.g., 2002).
        category_name (str): Rent category (e.g., "percentage").

    Returns:
        int: Amount expressed in *thousands* of US dollars.
    """
    return get_rent_amount_by_year_and_category(year, category_name)


@_tool
def sum_amounts_tool(amounts: List[int]) -> int:
    """Return the arithmetic sum of all integer amounts provided.

    Args:
        amounts (List[int]): A list of integers (each already in thousands of dollars).

    Returns:
        int: The summed total of *amounts*.
    """
    return sum_amounts(amounts)

# ----------------------------  Noise / decoy tools  ---------------------------- #

@_tool
def get_misc_financial_metric_tool(year: int, metric: str) -> float:
    """Return a miscellaneous financial metric (noise tool).

    Args:
        year (int): Fiscal year (e.g., 2005).
        metric (str): Metric name (e.g., "EBITDA").

    Returns:
        float: The stored metric value.
    """
    return get_misc_financial_metric(year, metric)


@_tool
def calculate_average_metric_tool(metric: str, start_year: int, end_year: int) -> float:
    """Calculate the average value for *metric* in the given year range.

    Args:
        metric (str): Metric name (e.g., "EBITDA").
        start_year (int): First year in the range.
        end_year (int): Last year in the range.

    Returns:
        float: Average value for the requested span.
    """
    return calculate_average_metric(metric, start_year, end_year)

# ---------------------------------------------------------------------------
# Agent factory
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct a smolagents ToolCallingAgent wired to all available tools.

    Args:
        model_name (str): The chat-model identifier (e.g., "gpt-3.5-turbo-0613").
        api_key (Optional[str]): Provider API key.
        api_base (Optional[str]): Alternative base URL for the API.

    Returns:
        ToolCallingAgent: A ready-to-use agent instance.
    """
    tools = [
        list_rent_categories_tool,
        get_category_id_tool,
        list_years_for_category_tool,
        get_rent_amount_by_year_and_category_tool,
        sum_amounts_tool,
        # decoys
        get_misc_financial_metric_tool,
        calculate_average_metric_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------


def main() -> None:  # pragma: no cover
    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be stored")
    parser.add_argument("--output_verbose", required=True, help="JSON file storing the agent's reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use")
    parser.add_argument("--api_key", default=None, help="Model provider API key")
    parser.add_argument("--api_base", default=None, help="Alternative base URL for the model provider")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and invoke agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.to_json() if hasattr(m, "to_json") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
