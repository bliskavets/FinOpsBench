import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# smolagents imports
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – installed in eval environment
    raise ImportError(
        "The 'smolagents' package is required to run this script. Install it via\n"  # noqa: E501
        "`pip install smolagents` before execution."  # noqa: E501
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_category_id,
    list_available_years,
    get_base_percentage,
    get_adjustments,
    sum_numbers,
    compute_percentage_change,
    format_as_percent,
    get_effective_percentage,
    get_environmental_tax_credit_impact,
)

# ---------------------------------------------------------------------------
# Wrap each domain function with a smolagents @tool decorator so that the LLM
# can call it.  Each docstring MUST include an Args / Returns section so that
# smolagents can derive an OpenAI-compatible JSON schema.
# ---------------------------------------------------------------------------


@make_tool
def get_category_id_tool(category_name: str) -> int:
    """Return the internal identifier of a tax-rate category.

    Args:
        category_name: Human-readable name of the category (case-insensitive).

    Returns:
        Integer identifier corresponding to *category_name* in the database.
    """
    return get_category_id(category_name)


@make_tool
def list_available_years_tool(category_name: str) -> List[int]:
    """List all fiscal years that have *base* data for a given category.

    Args:
        category_name: Name of the category whose years should be listed.

    Returns:
        A list of integer years (e.g., [2001, 2002, 2003]).
    """
    return list_available_years(category_name)


@make_tool
def get_base_percentage_tool(category_name: str, year: int) -> float:
    """Fetch the *base* percentage (prior to adjustments) for a category & year.

    Args:
        category_name: Tax-rate category.
        year: Fiscal year of interest.

    Returns:
        Base percentage value stored in the database.
    """
    return get_base_percentage(category_name, year)


@make_tool
def get_adjustments_tool(category_name: str, year: int) -> List[float]:
    """Retrieve all adjustment values applied to a category in a year.

    Args:
        category_name: Tax-rate category.
        year: Fiscal year.

    Returns:
        List of numeric adjustment amounts (may be empty).
    """
    return get_adjustments(category_name, year)


@make_tool
def sum_numbers_tool(values: List[float]) -> float:
    """Return the arithmetic sum of a list of numbers.

    Args:
        values: A list of floats or ints.

    Returns:
        Sum of the supplied *values*.
    """
    return sum_numbers(values)


@make_tool
def compute_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute percentage change from *old_value* to *new_value*.

    Args:
        old_value: Starting value (denominator).
        new_value: Ending value (numerator).

    Returns:
        Percentage change.  Negative result denotes a decrease.
    """
    return compute_percentage_change(old_value, new_value)


@make_tool
def format_as_percent_tool(value: float, decimals: int = 1) -> str:
    """Format a numeric value as a percent string.

    Args:
        value: Numeric value to format.
        decimals: Number of digits after the decimal point.

    Returns:
        Formatted string such as "-43.6%".
    """
    return format_as_percent(value, decimals)


@make_tool
def get_effective_percentage_tool(category_name: str, year: int) -> float:
    """Return base percentage plus adjustments for a category/year in one call.

    Args:
        category_name: Tax-rate category.
        year: Fiscal year.

    Returns:
        Effective percentage (base + Σ adjustments).
    """
    return get_effective_percentage(category_name, year)


@make_tool
def get_environmental_tax_credit_impact_tool(year: int) -> float:
    """Return the environmental tax-credit impact for *year* (mainly noise).

    Args:
        year: Fiscal year.

    Returns:
        Randomly generated environmental tax credit impact figure.
    """
    return get_environmental_tax_credit_impact(year)


# ---------------------------------------------------------------------------
# Helper to build the LLM agent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Assemble and return a ToolCallingAgent wired to our finance tools.

    Args:
        model_name: Hugging Face / OpenAI chat-model identifier.
        api_key: API key for the model provider.
        api_base: Optional custom API base.

    Returns:
        Configured ToolCallingAgent instance ready to run.
    """

    tool_list = [
        get_category_id_tool,
        list_available_years_tool,
        get_base_percentage_tool,
        get_adjustments_tool,
        sum_numbers_tool,
        compute_percentage_change_tool,
        format_as_percent_tool,
        get_effective_percentage_tool,
        get_environmental_tax_credit_impact_tool,  # intentional distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_list,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------


def main() -> None:  # noqa: D401
    """Run the agent with the supplied system prompt and save its outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning and tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use")
    parser.add_argument("--api_key", default=None, help="Provider API key")
    parser.add_argument("--api_base", default=None, help="Custom API base, if any")

    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and invoke the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Store verbose trace for debugging
    verbose_payload = {
        "answer": final_answer,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
