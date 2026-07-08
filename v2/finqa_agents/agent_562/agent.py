import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents.tools import tool as _make_tool
from smolagents import ToolCallingAgent

# ---------------------------------------------------------------------------
# Import domain-specific business-segment helpers (augmented toolbox)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_segment_identifier,
    get_annual_operating_profit_by_id,
    calculate_growth_rate,
    format_percentage,
    list_all_segment_names,
    sum_quarterly_operating_profit,
    get_annual_net_sales,
)

# ---------------------------------------------------------------------------
# Wrap every underlying Python function with @tool so the LLM can call it.
# Docstrings MUST have explicit parameter descriptions so that smolagents can
# build a JSON schema – missing descriptions were the root-cause of the previous
# runtime exception.
# ---------------------------------------------------------------------------

@_make_tool
def get_segment_identifier_tool(segment_name: str) -> int:  # noqa: D401
    """Look up the internal numeric ID for a business segment.

    Args:
        segment_name: Exact business-segment name (e.g., "Aeronautics").

    Returns:
        Integer primary-key value from the *segments* table.
    """
    return get_segment_identifier(segment_name)


@_make_tool
def get_annual_operating_profit_by_id_tool(segment_id: int, year: int) -> float:
    """Retrieve operating-profit figure (in millions USD).

    Args:
        segment_id: Numeric ID returned by *get_segment_identifier_tool*.
        year: Fiscal year of interest (e.g., 2014).

    Returns:
        Operating-profit amount in millions of USD.
    """
    return get_annual_operating_profit_by_id(segment_id, year)


@_make_tool
def calculate_growth_rate_tool(current: float, previous: float) -> float:
    """Calculate percentage growth between two numeric values.

    Args:
        current: Value for the current period.
        previous: Value for the comparison (prior) period.

    Returns:
        Percentage growth expressed as a plain float (e.g., 2.3).
    """
    return calculate_growth_rate(current, previous)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format a numeric percentage as a human-readable string.

    Args:
        value: Numeric percentage (e.g., 2.3456).
        decimals: Number of decimal places to include in the output string.

    Returns:
        Formatted percentage string such as "2.3%".
    """
    return format_percentage(value, decimals)

# --------------------------- supplementary / decoys ------------------------

@_make_tool
def list_all_segment_names_tool() -> List[str]:
    """Return all business-segment names present in the database.

    Returns:
        Alphabetically sorted list of segment names.
    """
    return list_all_segment_names()


@_make_tool
def sum_quarterly_operating_profit_tool(segment_id: int, year: int) -> float:
    """Aggregate quarterly rows into an annual operating-profit total.

    Args:
        segment_id: Numeric segment ID.
        year: Fiscal year.

    Returns:
        Annual operating-profit total obtained by summing quarterly data.
    """
    return sum_quarterly_operating_profit(segment_id, year)


@_make_tool
def get_annual_net_sales_tool(segment_id: int, year: int) -> float:
    """Fetch annual net-sales data (decoy metric).

    Args:
        segment_id: Numeric segment ID.
        year: Fiscal year.

    Returns:
        Net-sales amount in millions of USD.
    """
    return get_annual_net_sales(segment_id, year)


# ---------------------------------------------------------------------------
# Helper: construct the ToolCallingAgent with all declared tools
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent wired with our tool set."""

    tools = [
        get_segment_identifier_tool,
        get_annual_operating_profit_by_id_tool,
        calculate_growth_rate_tool,
        format_percentage_tool,
        # decoys
        list_all_segment_names_tool,
        sum_quarterly_operating_profit_tool,
        get_annual_net_sales_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the LLM agent on the financial-analysis task.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)  # result.output contains the assistant's final message

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "output": result.output,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()