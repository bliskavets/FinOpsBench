import argparse
import json
from pathlib import Path
from typing import List, Tuple, Dict, Any, Optional

# ---------------------------------------------------------------------------
# External dependency (smolagents)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation env is expected to have smolagents
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions imported from our augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_instruments,
    list_available_metrics,
    get_metric_value,
    calculate_percentage_growth,
    get_year_cpi,
    get_all_metrics_for_year,
)

################################################################################
# Wrap each Python function into a smolagents Tool object.
# NOTE: smolagents parses the function signature, therefore every parameter and
# *the return type* must be type-annotated.
################################################################################

@_make_tool
def search_instruments_tool(keyword: str) -> List[Tuple[int, str]]:
    """Search financial instruments by keyword.

    Args:
        keyword: A case-insensitive substring to look for in instrument names.

    Returns:
        A list of tuples ``(instrument_id, name)`` containing matching
        instruments sorted by their internal identifier.
    """
    return search_instruments(keyword)


@_make_tool
def list_available_metrics_tool(instrument_id: int) -> List[str]:
    """List all stored metric names for a given instrument.

    Args:
        instrument_id: The numeric identifier of the instrument.

    Returns:
        A list of metric names (strings) sorted alphabetically.
    """
    return list_available_metrics(instrument_id)


@_make_tool
def get_metric_value_tool(instrument_id: int, year: int, metric: str) -> float:
    """Retrieve a specific metric value for an instrument and fiscal year.

    Args:
        instrument_id: The instrument's numeric identifier.
        year: Four-digit fiscal year (e.g. 2014).
        metric: Name of the metric to retrieve, e.g. ``"grant_fair_value_per_share"``.

    Returns:
        The requested metric value as a floating-point number.
    """
    return get_metric_value(instrument_id, year, metric)


@_make_tool
def calculate_percentage_growth_tool(old_value: float, new_value: float, precision: int = 1) -> str:
    """Calculate percentage growth between two numeric values.

    Args:
        old_value: The baseline value (denominator).
        new_value: The comparison value (numerator).
        precision: Number of decimal places to include in the formatted result (default 1).

    Returns:
        A string such as ``"13.3%"`` representing the growth, rounded to the
        requested precision and suffixed with a percent sign.
    """
    return calculate_percentage_growth(old_value, new_value, precision)


# ---------------------------- Supplementary tools ---------------------------

@_make_tool
def get_year_cpi_tool(year: int) -> float:
    """Return the synthetic Consumer Price Index (CPI) for a given year.

    Args:
        year: Four-digit calendar year.

    Returns:
        The CPI value as a float.
    """
    return get_year_cpi(year)


@_make_tool
def get_all_metrics_for_year_tool(instrument_id: int, year: int) -> Dict[str, float]:
    """Fetch all metric/value pairs for an instrument in a particular year.

    Args:
        instrument_id: Numeric identifier of the instrument.
        year: Four-digit fiscal year.

    Returns:
        A dictionary mapping metric names to their numeric values for the
        specified instrument and year.
    """
    return get_all_metrics_for_year(instrument_id, year)


# Collect all Tool objects so that they can be registered with the agent
ALL_TOOL_OBJECTS = [
    search_instruments_tool,
    list_available_metrics_tool,
    get_metric_value_tool,
    calculate_percentage_growth_tool,
    # Distractors
    get_year_cpi_tool,
    get_all_metrics_for_year_tool,
]

# ---------------------------------------------------------------------------
# Helper to construct the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate a smolagents ToolCallingAgent wired to our tool set.

    Args:
        model_name: Identifier of the chat model (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key: Optional API key for the provider (passed through).
        api_base: Optional custom API base URL.

    Returns:
        A configured ``ToolCallingAgent`` ready to tackle the task.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=ALL_TOOL_OBJECTS,
        model=model,
        max_steps=10,          # generous upper bound for reasoning/tool use
        return_full_result=True,
    )
    return agent

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the RSU growth-rate QA agent with tool support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model provider")
    parser.add_argument("--api_base", default=None, help="Alternate base URL for the API (if any)")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning and tool-call trace",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt from disk
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist results
    Path(args.output).write_text(agent_result.output.strip())

    verbose_payload: Dict[str, Any] = {
        "final_answer": agent_result.output,
        "messages": [m.as_dict() if hasattr(m, "as_dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
