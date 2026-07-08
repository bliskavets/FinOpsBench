import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent.\n"
        "Install it with:    pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific wrapped functions (imported from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_segment_id_by_name,
    get_metric_id_by_name,
    get_raw_financial_result,
    convert_value_to_millions_usd,
    calculate_percentage_change,
    list_all_segments,
    list_all_metrics,
    get_unit_multiplier,
)

###############################################################################
# Tool wrappers – every function MUST have a complete Google-style docstring  #
# listing *all* parameters so that smolagents can auto-generate a JSON schema #
###############################################################################


@_make_tool
def get_segment_id_by_name_tool(segment_name: str) -> int:
    """Return the internal identifier for a business segment.

    Args:
        segment_name: The plain-English name of the segment (e.g. "Institutional Client Services").

    Returns:
        The integer primary-key ID that represents the requested segment in the database.
    """
    return get_segment_id_by_name(segment_name)


@_make_tool
def get_metric_id_by_name_tool(metric_name: str) -> int:
    """Return the internal identifier for a financial metric.

    Args:
        metric_name: The plain-English name of the metric (e.g. "Pre-Tax Earnings").

    Returns:
        The integer primary-key ID that represents the requested metric in the database.
    """
    return get_metric_id_by_name(metric_name)


@_make_tool
def get_raw_financial_result_tool(segment_id: int, metric_id: int, year: int) -> dict:
    """Return the raw numeric value and its unit for the given key.

    Args:
        segment_id: Integer ID of the business segment.
        metric_id:  Integer ID of the financial metric.
        year:       Fiscal year for which the value should be fetched (e.g. 2014).

    Returns:
        A dictionary with two keys:
            value: The raw numeric figure as stored in the DB (float).
            unit:  The measurement unit of *value* (str), e.g. "thousands_usd".
    """
    value, unit = get_raw_financial_result(segment_id, metric_id, year)
    return {"value": value, "unit": unit}


@_make_tool
def convert_value_to_millions_usd_tool(raw_value: float, unit_name: str) -> float:
    """Convert a raw value expressed in *unit_name* into millions of USD.

    Args:
        raw_value: Numeric value to convert (as retrieved from get_raw_financial_result).
        unit_name: The unit of *raw_value* (e.g. "thousands_usd").

    Returns:
        The amount expressed in *millions* of U.S. dollars.
    """
    return convert_value_to_millions_usd(raw_value, unit_name)


@_make_tool
def calculate_percentage_change_tool(current_value: float, previous_value: float) -> float:
    """Calculate the percentage change from *previous_value* to *current_value*.

    Args:
        current_value: The more recent value (numerator).
        previous_value: The baseline value against which change is measured (denominator).

    Returns:
        Percentage change, positive or negative, expressed as a float (e.g. 10.5 for +10.5%).
    """
    return calculate_percentage_change(current_value, previous_value)


# ---- Optional / distractor tools ------------------------------------------


@_make_tool
def list_all_segments_tool() -> List[str]:
    """List the names of all available business segments.

    Returns:
        A list of segment names. This tool is *not* needed for the shortest path to the answer.
    """
    return list_all_segments()


@_make_tool
def list_all_metrics_tool() -> List[str]:
    """List the names of all available financial metrics.

    Returns:
        A list of metric names. Provided mainly as a distractor.
    """
    return list_all_metrics()


@_make_tool
def get_unit_multiplier_tool(unit_name: str) -> float:
    """Return the multiplier that converts *unit_name* amounts to millions of USD.

    Args:
        unit_name: The unit key to inspect (e.g. "billions_usd").

    Returns:
        Multiplier (float) that, when multiplied by a raw value expressed in *unit_name*,
        yields the amount in millions of USD.
    """
    return get_unit_multiplier(unit_name)


###############################################################################
# Helper to build the ToolCallingAgent
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a ToolCallingAgent wired with all public tools.

    Args:
        model_name: The identifier of the chat model (e.g. "gpt-3.5-turbo-0613").
        api_key:    API key for the model provider.
        api_base:   Optional alternative base URL for the provider.

    Returns:
        An instance of ToolCallingAgent ready to execute the task.
    """

    tool_objects: List[Tool] = [
        get_segment_id_by_name_tool,
        get_metric_id_by_name_tool,
        get_raw_financial_result_tool,
        convert_value_to_millions_usd_tool,
        calculate_percentage_change_tool,
        # optional helpers
        list_all_segments_tool,
        list_all_metrics_tool,
        get_unit_multiplier_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------


def main() -> None:
    """Run the LLM agent and save its answer along with a verbose trace."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Alternative base URL (optional)")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer to")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's full reasoning & tool-call trace will be stored",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent & run
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())

    # Serialise verbose trace. The structure of `result.messages` may vary across
    # smolagents versions, so we defensively fall back to string conversion.
    messages_serialised = []
    for m in result.messages:
        if hasattr(m, "model_dump"):
            messages_serialised.append(m.model_dump())
        elif hasattr(m, "dict"):
            messages_serialised.append(m.dict())  # type: ignore[attr-defined]
        else:
            messages_serialised.append(str(m))

    verbose_payload = {
        "final_output": result.output,
        "messages": messages_serialised,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
