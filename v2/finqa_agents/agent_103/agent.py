import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents import ToolCallingAgent  # type: ignore
from smolagents.models import OpenAIModel  # type: ignore
from smolagents.tools import tool as make_tool  # type: ignore

# ---------------------------------------------------------------------------
# Import the domain-specific helper functions implemented in tools_augmented
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402
    list_fiscal_years,
    list_property_categories,
    list_relevant_property_categories,
    list_countries,
    get_square_feet,
    sum_square_feet_for_country,
    sum_square_feet_worldwide,
    compute_percentage,
)

# ---------------------------------------------------------------------------
# Wrap each low-level helper with the @tool decorator so that the LLM can call
# them explicitly.  IMPORTANT: smolagents parses docstrings to generate the
# JSON schema for every function – therefore **every parameter must be listed
# and described in the docstring**.  Missing descriptions were the root cause
# of the previous crash.
# ---------------------------------------------------------------------------

@make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return all fiscal years for which property-square-footage data exists.

    Returns:
        A list of fiscal years sorted in ascending order.
    """
    return list_fiscal_years()


@make_tool
def list_property_categories_tool() -> List[str]:
    """Return every property category tracked in the dataset.

    Returns:
        A list of category strings (e.g. ``owned``, ``leased`` …).
    """
    return list_property_categories()


@make_tool
def list_relevant_property_categories_tool() -> List[str]:
    """Return the subset of categories representing *utilised* property.

    Returns:
        Currently this is the pair [ ``owned``, ``leased`` ].
    """
    return list_relevant_property_categories()


@make_tool
def list_countries_tool() -> List[str]:
    """Return all countries present in the property dataset.

    Returns:
        A list of country names sorted alphabetically.
    """
    return list_countries()


@make_tool
def get_square_feet_tool(country: str, category: str, fiscal_year: int) -> float:
    """Return square footage (in thousands of sq ft) for one data point.

    Args:
        country: Country name (case-insensitive).
        category: Property category such as ``owned`` or ``leased`` (case-insensitive).
        fiscal_year: Fiscal year of interest (e.g. ``2019``).

    Returns:
        Square footage in *thousands* of square feet for the specified tuple.
    """
    return get_square_feet(country, category, fiscal_year)


@make_tool
def sum_square_feet_for_country_tool(country: str, fiscal_year: int) -> float:
    """Aggregate utilised-property square footage for one country.

    Args:
        country: Country name whose property footprint should be summed.
        fiscal_year: Fiscal year (e.g. ``2019``).

    Returns:
        Total square footage (thousands of sq ft) across the *owned* and *leased*
        categories for the given country and year.
    """
    return sum_square_feet_for_country(country, fiscal_year)


@make_tool
def sum_square_feet_worldwide_tool(fiscal_year: int) -> float:
    """Aggregate utilised-property square footage for the entire world.

    Args:
        fiscal_year: Fiscal year to aggregate over.

    Returns:
        Worldwide total square footage (thousands of sq ft) across the utilised
        categories for the given year.
    """
    return sum_square_feet_worldwide(fiscal_year)


@make_tool
def compute_percentage_tool(part: float, whole: float, precision: int = 1) -> str:
    """Convert a ratio (*part / whole*) into a human-readable percentage.

    Args:
        part: Numerator value.
        whole: Denominator value (must be non-zero).
        precision: Number of decimal places to include (default = 1).

    Returns:
        Percentage string (e.g. ``"59.7%"``).
    """
    return compute_percentage(part, whole, precision)


# The list supplied to the agent constructor
TOOLS = [
    list_fiscal_years_tool,
    list_property_categories_tool,
    list_relevant_property_categories_tool,
    list_countries_tool,
    get_square_feet_tool,
    sum_square_feet_for_country_tool,
    sum_square_feet_worldwide_tool,
    compute_percentage_tool,
]


# ---------------------------------------------------------------------------
# Helper to spin up a ToolCallingAgent instance
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate the underlying chat model and wrap it inside a ToolCallingAgent."""
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent on the provided system prompt and save its answer."""

    parser = argparse.ArgumentParser(description="Run the property-share QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the full agent run (thoughts, tool calls, …)",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use via smolagents")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider (e.g. OpenAI)")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "output": result.output,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()