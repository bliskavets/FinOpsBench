import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents.tools import tool as _tool
from smolagents import ToolCallingAgent

# ---------------------------------------------------------------------------
# Domain-specific tools coming from our augmented tool layer
# ---------------------------------------------------------------------------
import tools_augmented as taug

###############################################################################
# Wrapper helpers – expose *each* underlying Python function as a smol-agents
# "Tool" with a fully-specified, parseable docstring (Args/Returns required).
###############################################################################

@_tool
def list_available_metric_codes_tool() -> List[str]:
    """List every financial metric code stored in the catalog.

    Returns:
        A list of metric codes such as ``["OPMARGIN", "REVENUE", ...]``.
    """

    return taug.list_available_metric_codes()


@_tool
def get_metric_name_tool(metric_code: str) -> str:
    """Translate a metric code to its descriptive name.

    Args:
        metric_code: The short metric identifier (e.g. ``"OPMARGIN"``).

    Returns:
        A human-readable metric name such as ``"Operating Margin"``.
    """

    return taug.get_metric_name(metric_code)


@_tool
def list_fiscal_years_tool(analysis_only: bool = True, descending: bool = True) -> List[int]:
    """Return the fiscal years contained in the dataset.

    Args:
        analysis_only: If ``True`` (default) years flagged as *distractors* are
            filtered out.
        descending: If ``True`` (default) years are sorted newest-to-oldest.

    Returns:
        A list of integer fiscal years, e.g. ``[2014, 2013, 2012]``.
    """

    return taug.list_fiscal_years(analysis_only=analysis_only, descending=descending)


@_tool
def get_year_attributes_tool(year: int) -> dict:
    """Fetch meta-information for a given fiscal year.

    Args:
        year: The fiscal year (e.g. ``2014``).

    Returns:
        A dictionary containing keys such as ``description`` and
        ``include_in_analysis``.
    """

    return taug.get_year_attributes(year)


@_tool
def fetch_metric_value_tool(year: int, metric_code: str) -> float:
    """Retrieve the *yearly* numeric value for a metric.

    Args:
        year: Fiscal year (e.g. ``2014``).
        metric_code: Short code of the metric to fetch (e.g. ``"OPMARGIN"``).

    Returns:
        The numeric metric value as a float – for instance ``21.0`` for a 21 % margin.
    """

    return taug.fetch_metric_value(year, metric_code)


@_tool
def calculate_average_tool(values: List[float]) -> float:
    """Compute the arithmetic mean of a list of numbers.

    Args:
        values: Sequence of floats.

    Returns:
        The average of ``values``.
    """

    return taug.calculate_average(values)


@_tool
def calculate_median_tool(values: List[float]) -> float:
    """Compute the median of a list of numbers (decoy helper).

    Args:
        values: Sequence of floats.

    Returns:
        The median value.
    """

    return taug.calculate_median(values)


@_tool
def absolute_difference_tool(a: float, b: float, decimals: int = 2) -> float:
    """Return the absolute difference ``|a − b|`` rounded to ``decimals`` places.

    Args:
        a: First numeric value.
        b: Second numeric value.
        decimals: Number of decimal places to round to (default 2).

    Returns:
        The rounded absolute difference.
    """

    return taug.absolute_difference(a, b, decimals=decimals)


@_tool
def format_percentage_tool(value: float) -> str:
    """Convert a float to a percentage string.

    Args:
        value: Numeric value such as ``0.87``.

    Returns:
        A string formatted with a trailing percent sign, e.g. ``"0.87%"``.
    """

    return taug.format_percentage(value)

# ---------------------------------------------------------------------------
# *Decoy* / noise tools – included to increase the action space
# ---------------------------------------------------------------------------

@_tool
def list_quarters_tool() -> List[int]:
    """Return valid quarter identifiers (1–4).

    Returns:
        The list ``[1, 2, 3, 4]``.
    """

    return taug.list_quarters()


@_tool
def fetch_quarterly_metric_value_tool(year: int, quarter: int, metric_code: str) -> float:
    """Fetch a quarterly-level metric value (primarily a distractor).

    Args:
        year: Fiscal year, e.g. ``2014``.
        quarter: Quarter number ``1``–``4``.
        metric_code: Metric code such as ``"OPMARGIN"``.

    Returns:
        The numeric metric value for the requested quarter.
    """

    return taug.fetch_quarterly_metric_value(year, quarter, metric_code)


@_tool
def get_random_scenario_note_tool() -> str:
    """Return a random narrative note from the scenario (pure noise).

    Returns:
        A string containing one note.
    """

    return taug.get_random_scenario_note()

###############################################################################
# Agent factory
###############################################################################

def build_agent(model_name: str = "gpt-3.5-turbo-0613", *, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate a smol-agents ToolCallingAgent wired to our tool wrappers.

    Args:
        model_name: Identifier of the chat model (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key: OpenAI or compatible API key.
        api_base: Optional alternative base URL.

    Returns:
        A configured ``ToolCallingAgent`` instance ready for inference.
    """

    toolset = [
        list_available_metric_codes_tool,
        get_metric_name_tool,
        list_fiscal_years_tool,
        get_year_attributes_tool,
        fetch_metric_value_tool,
        calculate_average_tool,
        calculate_median_tool,
        absolute_difference_tool,
        format_percentage_tool,
        # decoys
        list_quarters_tool,
        fetch_quarterly_metric_value_tool,
        get_random_scenario_note_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=12,          # generous budget
        verbosity_level=20,    # capture intermediate reasoning
        return_full_result=True,
    )

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    """Run the agent on a given system prompt and persist its outputs."""

    parser = argparse.ArgumentParser(description="Run the tool-enabled financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument("--output_verbose", required=True, help="JSON file storing the reasoning/tool-call trace.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed).")
    parser.add_argument("--api_base", default=None, help="Optional alternative API base URL.")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt from file
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist the final answer
    Path(args.output).write_text(agent_result.output.strip())

    # 4️⃣  Persist the full reasoning / tool-call trace for debugging
    trace_obj = {
        "output": agent_result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(trace_obj, indent=2))


if __name__ == "__main__":
    main()
