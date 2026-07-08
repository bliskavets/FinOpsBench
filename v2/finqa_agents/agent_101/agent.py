import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# third-party – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as e:  # pragma: no cover – evaluation environment provides it
    raise ImportError(
        "The 'smolagents' package is required but not installed.\n"
        "Install it with:  pip install smolagents"
    ) from e

# ---------------------------------------------------------------------------
# domain-specific helpers (our augmented toolkit)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_segments,
    list_metrics_for_segment,
    list_years_for_metric,
    get_metric_value,
    calculate_growth_rate,
    get_metric_dict_for_year,
)

###############################################################################
# smolagents wants each exposed tool to have a well-formed Google-style
# docstring with explicit *Args* / *Returns* sections so that it can generate
# a JSON schema for the function signature.  We therefore provide such
# docstrings below.
###############################################################################


@_make_tool
def list_segments_tool() -> List[str]:
    """Return all business-segment names tracked in the database.

    Returns:
        List[str]: A list containing the names of all business segments in
        alphabetical order.
    """

    return list_segments()


@_make_tool
def list_metrics_for_segment_tool(segment_name: str) -> List[str]:
    """List the metrics that exist for a given business segment.

    Args:
        segment_name (str): The exact name of the business segment, e.g.
            "Aeronautics".

    Returns:
        List[str]: All metric names that are stored for *segment_name* in
        alphabetical order.  Example metric names include
        "operating_profit", "net_sales", etc.
    """

    return list_metrics_for_segment(segment_name)


@_make_tool
def list_years_for_metric_tool(segment_name: str, metric_name: str) -> List[int]:
    """List the fiscal years for which a metric is available.

    Args:
        segment_name (str): Name of the business segment (e.g., "Aeronautics").
        metric_name  (str): Name of the metric (e.g., "operating_profit").

    Returns:
        List[int]: Sorted list of years (e.g., [2010, 2011, 2012]) for which a
        value exists for *(segment_name, metric_name)*.
    """

    return list_years_for_metric(segment_name, metric_name)


@_make_tool
def get_metric_value_tool(segment_name: str, metric_name: str, year: int) -> float:
    """Return the numeric value of a metric for a given year.

    Args:
        segment_name (str): Business-segment name.
        metric_name  (str): Metric name.
        year         (int): Fiscal year of interest.

    Returns:
        float: The value associated with *(segment_name, metric_name, year)*.
    """

    return get_metric_value(segment_name, metric_name, year)


@_make_tool
def calculate_growth_rate_tool(old_value: float, new_value: float) -> float:
    """Compute percentage growth between two numeric values.

    Args:
        old_value (float): The initial value (denominator).
        new_value (float): The subsequent value (numerator).

    Returns:
        float: Percentage growth from *old_value* to *new_value* rounded to one
        decimal place.  For example, (110, 121) → 10.0.
    """

    return calculate_growth_rate(old_value, new_value)


# A convenience / context tool – not required for the optimal path but may be
# useful for exploration.
@_make_tool
def get_metric_dict_for_year_tool(segment_name: str, year: int) -> dict:
    """Return a mapping of all metrics for *segment_name* in *year*.

    Args:
        segment_name (str): Business-segment name.
        year         (int): Fiscal year.

    Returns:
        dict: Mapping from metric-name to numeric value for the given segment &
        year.  Provided mainly for additional context; not essential for the
        shortest reasoning chain.
    """

    return get_metric_dict_for_year(segment_name, year)


###############################################################################
# Assemble the ToolCallingAgent
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct a *smolagents* ToolCallingAgent wired to our financial tools.

    Args:
        model_name (str): Identifier of the chat model (OpenAI-compatible).
        api_key    (str, optional): API key, falls back to env var if *None*.
        api_base   (str, optional): Alternative base URL for OpenAI-compatible
            endpoints.

    Returns:
        ToolCallingAgent: Ready-to-run agent instance.
    """

    tools: List[Tool] = [
        list_segments_tool,
        list_metrics_for_segment_tool,
        list_years_for_metric_tool,
        get_metric_value_tool,
        calculate_growth_rate_tool,
        get_metric_dict_for_year_tool,  # non-essential but harmless
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial-QA tool-using agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the agent's reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (can fall back to env var)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL if using a proxy/alt provider")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt.
    # ------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # 2️⃣  Build and run agent.
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs.
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    # The *messages* list contains ChatMessage objects that are not JSON‐serialisable
    # by default; we therefore record their repr() strings for debugging.
    verbose_payload = {
        "output": final_answer,
        "messages": [repr(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
