import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_executive_id,
    get_option_grant_row,
    get_price_by_id,
    multiply,
    convert_to_millions,
    get_executive_division,
    list_executives_in_division,
    average_option_count_for_year,
    max_exercise_price_year,
)

################################################################################
#                          Tool wrappers                                       #
################################################################################

@_make_tool
def get_executive_id_tool(name: str) -> int:
    """Return the unique numeric identifier of an executive.

    Args:
        name: Full legal name of the executive (case-insensitive).

    Returns:
        The primary-key id that uniquely identifies the executive in the
        database, or **0** if the executive cannot be found.
    """
    return get_executive_id(name) or 0


@_make_tool
def get_option_grant_row_tool(executive_id: int, year: int) -> List[int]:
    """Fetch the stock-option grant row.

    Args:
        executive_id: Numeric identifier obtained from ``get_executive_id_tool``.
        year: Calendar year of the grant (e.g. 2008).

    Returns:
        A list ``[option_count, price_id]``. If no grant exists the list is
        empty.
    """
    row = get_option_grant_row(executive_id, year)
    return list(row) if row else []


@_make_tool
def get_price_by_id_tool(price_id: int) -> float:
    """Return the exercise price corresponding to *price_id*.

    Args:
        price_id: Foreign-key identifier from the ``option_prices`` table.

    Returns:
        Exercise price per option (USD). Returns **0.0** if the id is invalid.
    """
    return get_price_by_id(price_id) or 0.0


@_make_tool
def multiply_tool(a: float, b: float) -> float:
    """Multiply two numbers.

    Args:
        a: First factor.
        b: Second factor.

    Returns:
        The mathematical product ``a * b``.
    """
    return multiply(a, b)


@_make_tool
def convert_to_millions_tool(amount: float, decimals: int = 1) -> float:
    """Convert a USD amount to millions and round the result.

    Args:
        amount: Dollar amount to convert.
        decimals: Number of digits after the decimal point (default **1**).

    Returns:
        The amount expressed in millions of dollars, rounded to the requested
        precision.
    """
    return convert_to_millions(amount, decimals)

# ---------------------------------------------------------------------------
# Supplementary / distraction tools                                           
# ---------------------------------------------------------------------------

@_make_tool
def get_executive_division_tool(name: str) -> str:
    """Return the business division of an executive (metadata only).

    Args:
        name: Full legal name of the executive (case-insensitive).

    Returns:
        The division name (string). Returns an empty string if not found.
    """
    return get_executive_division(name) or ""


@_make_tool
def list_executives_in_division_tool(division: str) -> List[str]:
    """List the executives who belong to a given division.

    Args:
        division: Name of the business division (case-insensitive).

    Returns:
        A list of executive names working in the specified division. Returns an
        empty list if the division does not exist or has no members.
    """
    return list_executives_in_division(division)


@_make_tool
def average_option_count_for_year_tool(year: int) -> float:
    """Compute the average option-grant size for a particular year.

    Args:
        year: Calendar year (e.g. 2008).

    Returns:
        The average ``option_count`` across all executives for *year*. Returns
        **0.0** if no grants exist for that year.
    """
    return average_option_count_for_year(year) or 0.0


@_make_tool
def max_exercise_price_year_tool() -> List[Any]:
    """Return the year with the highest exercise price on record.

    Args:
        None

    Returns:
        A two-element list ``[year, highest_price]`` indicating the year with
        the maximum recorded exercise price and the price itself.
    """
    return list(max_exercise_price_year())

# ---------------------------------------------------------------------------
# Helper – build the agent instance                                           
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to all declared tools.

    Args:
        model_name: Identifier for the chat model (e.g. ``gpt-3.5-turbo-0613``).
        api_key: API key for the model provider.
        api_base: Optional custom base URL for the API.

    Returns:
        Configured ``ToolCallingAgent`` instance ready for inference.
    """

    tool_list = [
        get_executive_id_tool,
        get_option_grant_row_tool,
        get_price_by_id_tool,
        multiply_tool,
        convert_to_millions_tool,
        # decoys
        get_executive_division_tool,
        list_executives_in_division_tool,
        average_option_count_for_year_tool,
        max_exercise_price_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_list,
        model=model,
        max_steps=12,
        verbosity_level=0,
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# CLI entry-point                                                             
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the agent on the provided system prompt and persist the outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    answer_str = result.output.strip() if hasattr(result, "output") else str(result).strip()

    verbose_payload: Dict[str, Any] = {
        "answer": answer_str,
        "messages": getattr(result, "messages", None),
    }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(answer_str)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, default=str))


if __name__ == "__main__":
    main()
