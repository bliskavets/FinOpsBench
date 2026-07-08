import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific tool functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_business_units,
    get_unit_operating_profit,
    list_years_with_operating_profit,
    sum_numbers,
    average_numbers,
    get_unit_net_sales,          # ← distractor
    get_unit_operating_margin,   # ← distractor
)

# ---------------------------------------------------------------------------
# Tool wrappers.  Each docstring describes all parameters so that the
# smolagents helper can autogenerate JSON schemas.
# ---------------------------------------------------------------------------


@_make_tool
def list_business_units_tool(segment_name: str) -> List[str]:
    """Return the business-unit names that compose *segment_name*.

    Args:
        segment_name: Business-segment name, e.g. "Electronic Systems".
    Returns:
        An alphabetically-sorted list with the names of the business units that
        belong to the given segment.
    """
    return list_business_units(segment_name)


@_make_tool
def get_unit_operating_profit_tool(unit_name: str, year: int) -> float:
    """Retrieve *unit_name*'s operating profit for *year* (in millions USD).

    Args:
        unit_name: Business-unit name (e.g. "Mission Systems & Sensors").
        year:      Fiscal year (e.g. 2009).
    Returns:
        Operating-profit value expressed in millions.
    """
    return get_unit_operating_profit(unit_name, year)


@_make_tool
def list_years_with_operating_profit_tool(segment_name: str) -> List[int]:
    """List fiscal years for which any operating-profit data exists.

    Args:
        segment_name: Name of the segment (e.g. "Electronic Systems").
    Returns:
        Sorted list of years (integers).
    """
    return list_years_with_operating_profit(segment_name)


@_make_tool
def sum_numbers_tool(values: List[float]) -> float:
    """Return the arithmetic sum of *values*.

    Args:
        values: List of numbers.
    Returns:
        Sum of the supplied numbers.
    """
    return sum_numbers(values)


@_make_tool
def average_numbers_tool(values: List[float]) -> float:
    """Return the arithmetic mean of *values*.

    Args:
        values: List of numbers.
    Returns:
        Arithmetic mean of the supplied numbers.
    """
    return average_numbers(values)


# ------------------------- Distractor tools -------------------------


@_make_tool
def get_unit_net_sales_tool(unit_name: str, year: int) -> float:
    """Return *unit_name*'s net sales for *year* (in millions USD).

    Args:
        unit_name: Business-unit name.
        year:      Fiscal year.
    Returns:
        Net-sales figure (millions USD).
    """
    return get_unit_net_sales(unit_name, year)


@_make_tool
def get_unit_operating_margin_tool(unit_name: str, year: int) -> float:
    """Return *unit_name*'s operating margin (%) for *year*.

    Args:
        unit_name: Business-unit name.
        year:      Fiscal year.
    Returns:
        Operating-margin percentage.
    """
    return get_unit_operating_margin(unit_name, year)


# ---------------------------------------------------------------------------
# Helper – build a ToolCallingAgent wired to our tools
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a *smolagents* ToolCallingAgent instance."""

    tool_objects = [
        list_business_units_tool,
        get_unit_operating_profit_tool,
        list_years_with_operating_profit_tool,
        sum_numbers_tool,
        average_numbers_tool,
        get_unit_net_sales_tool,        # distractor
        get_unit_operating_margin_tool, # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=15,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for agent reasoning / tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the model API")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & invoke agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)

    # The return type may vary depending on the model behaviour.  We accept:
    #   • a bare str / int / float  (model responded directly)
    #   • an object with `.output` & `.messages` (ToolCallingAgent default)
    if hasattr(result, "output"):
        final_answer = str(result.output).strip()
        messages = result.messages  # type: ignore[attr-defined]
    else:
        final_answer = str(result).strip()
        messages = []  # no detailed trace available

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, default=str, indent=2))


if __name__ == "__main__":
    main()
