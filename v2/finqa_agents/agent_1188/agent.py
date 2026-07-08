import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party: smolagents (the evaluation container is expected to provide it)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – provided by evaluation env
    raise ImportError(
        "The 'smolagents' package must be installed in the execution environment.") from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from *our* augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_index_id_by_name,
    get_annual_closing_value,
    calculate_percentage_change,
    format_percentage,
    list_all_indices,
    get_dividend_yield,
    average_monthly_value,
    compare_total_return,
)

###############################################################################
# Wrap each domain function with smolagents' `@tool` decorator               ##
###############################################################################


@_make_tool
def get_index_id_by_name_tool(index_name: str) -> int:
    """Return the internal numeric identifier for an *index name*.

    Args:
        index_name: Human-readable name of the index (e.g. "S&P 500").

    Returns:
        The integer `index_id` used internally by the database.
    """

    return get_index_id_by_name(index_name)


@_make_tool
def get_annual_closing_value_tool(index_id: int, year: int) -> float:
    """Return the rebased *annual closing value* for a given index and year.

    Args:
        index_id: Numeric identifier obtained via ``get_index_id_by_name_tool``.
        year: Four-digit calendar year (e.g. 2016).

    Returns:
        The closing value, **rebased to 100 in the base year**.
    """

    return get_annual_closing_value(index_id, year)


@_make_tool
def calculate_percentage_change_tool(start_value: float, end_value: float) -> float:
    """Compute the percentage change from *start_value* to *end_value*.

    Args:
        start_value: Starting numeric value.
        end_value: Ending numeric value.

    Returns:
        Percentage change expressed as a float (e.g. ``98.2``).
    """

    return calculate_percentage_change(start_value, end_value)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format a floating-point *value* as a percentage string.

    Args:
        value: Numeric percentage to format (e.g. ``98.23``).
        decimals: Number of decimal places to keep (default: 1).

    Returns:
        A string such as ``"98.2%"``.
    """

    return format_percentage(value, decimals)


# --------------------------- supplementary / distractor tools ------------- #


@_make_tool
def list_all_indices_tool() -> List[str]:
    """List every index stored in the synthetic database.

    Returns:
        A list of index names sorted alphabetically.
    """

    return list_all_indices()


@_make_tool
def get_dividend_yield_tool(index_name: str, year: int) -> float:
    """Return the dividend yield for an index in a specific year.

    Args:
        index_name: Name of the index (e.g. "S&P 500").
        year: Four-digit calendar year.

    Returns:
        Dividend yield expressed as a percentage (float).
    """

    return get_dividend_yield(index_name, year)


@_make_tool
def average_monthly_value_tool(index_name: str, year: int) -> float:
    """Return the average of the 12 monthly values for *index_name* and *year*.

    Args:
        index_name: Name of the index.
        year: Calendar year.

    Returns:
        Average of the 12 monthly values (float).
    """

    return average_monthly_value(index_name, year)


@_make_tool
def compare_total_return_tool(index_name_a: str, index_name_b: str, year: int) -> str:
    """Compare total return of *two* indices for a given year.

    Args:
        index_name_a: First index name.
        index_name_b: Second index name.
        year: Calendar year to compare.

    Returns:
        A human-readable sentence describing which index outperformed.
    """

    return compare_total_return(index_name_a, index_name_b, year)


# ---------------------------------------------------------------------------
# Helper: build ToolCallingAgent instance
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a `ToolCallingAgent` wired up to the toolset.

    Args:
        model_name: Name/id of the chat model (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key: OpenAI API key (or similar) – may be ``None`` if already set.
        api_base: Optional custom API base URL.

    Returns:
        A ready-to-use ``ToolCallingAgent`` instance.
    """

    tool_objects: List[Tool] = [
        get_index_id_by_name_tool,
        get_annual_closing_value_tool,
        calculate_percentage_change_tool,
        format_percentage_tool,
        list_all_indices_tool,
        get_dividend_yield_tool,
        average_monthly_value_tool,
        compare_total_return_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,      # generous exploration budget
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# Command-line entry point                                                   
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional base URL for the API")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be stored")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store the full agent trace")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt text
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs for the evaluation harness
    # Write the succinct answer
    Path(args.output).write_text(result.output.strip())

    # Build a JSON-serialisable verbose payload
    verbose_payload = {
        "output": result.output,
        "messages": [str(m) for m in getattr(result, "messages", [])],
        "steps_taken": getattr(result, "steps", None),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
