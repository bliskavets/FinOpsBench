import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party imports (provided by evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install with\n"
        "   pip install smolagents\n" + str(exc)
    )

# ---------------------------------------------------------------------------
# Domain-specific business logic – import actual implementations
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_derivative_types,
    find_derivative_types_containing,
    list_years_for_derivative,
    get_notional_record,
    convert_to_million,
    calculate_ratio,
    get_latest_year,
    average_notional_for_year,
)

###############################################################################
#                           Tool wrappers                                     #
###############################################################################
# NOTE: smolagents inspects the *docstring* to auto-generate OpenAI-tool JSON  #
# schema.  Therefore, every parameter must be explicitly documented.           #
###############################################################################


@_make_tool
def list_derivative_types_tool() -> List[str]:
    """Return all derivative categories present in the synthetic database.

    Returns:
        List[str]: Every derivative instrument type stored in the DB, sorted
        alphabetically.
    """
    return list_derivative_types()


@_make_tool
def find_derivative_types_containing_tool(keyword: str) -> List[str]:
    """Find derivative type names that contain a given *keyword* (case-insensitive).

    Args:
        keyword (str): Sub-string to look for inside derivative type names.

    Returns:
        List[str]: Matching derivative type names ordered alphabetically.
    """
    return find_derivative_types_containing(keyword)


@_make_tool
def list_years_for_derivative_tool(derivative_type: str) -> List[int]:
    """List fiscal years for which we have data for a specific derivative.

    Args:
        derivative_type (str): Exact derivative type name (e.g. "interest_rate_swap").

    Returns:
        List[int]: Sorted list of fiscal years with available notionals.
    """
    return list_years_for_derivative(derivative_type)


@_make_tool
def get_notional_record_tool(year: int, derivative_type: str) -> dict:
    """Retrieve the raw notional *amount* and *unit* for a derivative in a year.

    Args:
        year (int): Fiscal year of interest (e.g., 2003).
        derivative_type (str): Derivative instrument name.

    Returns:
        dict: Mapping with keys ``amount`` (float) and ``unit`` (str – "million" | "billion").
    """
    return get_notional_record(year, derivative_type)


@_make_tool
def convert_to_million_tool(amount: float, unit: str) -> float:
    """Convert an *amount* expressed in ``unit`` to *millions*.

    Args:
        amount (float): Numerical value to convert.
        unit (str): Either "million" or "billion".

    Returns:
        float: Value converted to millions of dollars.
    """
    return convert_to_million(amount, unit)


@_make_tool
def calculate_ratio_tool(numerator: float, denominator: float, precision: int = 2) -> float:
    """Compute ``numerator / denominator`` rounded to ``precision`` decimal places.

    Args:
        numerator (float): Value to appear on top of the fraction.
        denominator (float): Value to appear at the bottom (must be non-zero).
        precision (int, optional): Number of decimal places. Defaults to 2.

    Returns:
        float: Rounded ratio.
    """
    return calculate_ratio(numerator, denominator, precision)

# --------------------------- supplementary tools --------------------------- #


@_make_tool
def get_latest_year_tool() -> int:
    """Return the most recent fiscal year present in the database.

    Returns:
        int: Latest fiscal year with any notional data.
    """
    return get_latest_year()


@_make_tool
def average_notional_for_year_tool(year: int) -> float:
    """Compute the average notional (in millions) across *all* derivatives for *year*.

    Args:
        year (int): Fiscal year.

    Returns:
        float: Mean notional amount expressed in millions of USD.
    """
    return average_notional_for_year(year)

###############################################################################
#                         Agent construction helper                           #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to every tool defined above.

    Args:
        model_name (str): ID of the chat model (e.g., "gpt-3.5-turbo-0613").
        api_key (str | None): API key for the LLM provider.
        api_base (str | None): Optional custom base URL.

    Returns:
        ToolCallingAgent: Ready-to-run smolagents agent.
    """

    tools = [
        list_derivative_types_tool,
        find_derivative_types_containing_tool,
        list_years_for_derivative_tool,
        get_notional_record_tool,
        convert_to_million_tool,
        calculate_ratio_tool,
        # extras
        get_latest_year_tool,
        average_notional_for_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=0,
        return_full_result=True,
    )


###############################################################################
#                                CLI                                          #
###############################################################################


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool calling.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for verbose run output")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI compatible base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent & run
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()
    verbose_payload = {
        "answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }

    # 3️⃣  Persist results
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
