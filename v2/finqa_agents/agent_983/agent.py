import argparse
import json
from pathlib import Path
from typing import Optional, List, Any

# ---------------------------------------------------------------------------
# External dependencies – expected to be available in the evaluation runtime
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for agent execution.\n"
        "Install it with:   pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific callable helpers (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_years_with_quarterly_data,
    get_total_net_sales,
    get_total_operating_profit,
    compute_operating_margin,
    calculate_average,
    # distraction helpers
    get_yearly_summary_metric,
    get_metric_description,
)

###############################################################################
# Tool wrappers – each function *must* contain Google-style docstrings so that
# smolagents can auto-derive the JSON schema.  Every parameter is documented.
###############################################################################

@_make_tool
def list_years_with_quarterly_data_tool(segment_name: str, start_year: int, end_year: int) -> List[int]:
    """Return fiscal years that have quarterly data for *segment_name*.

    Args:
        segment_name (str): Business segment name (e.g., "Aeronautics").
        start_year (int):   First fiscal year of the inclusive range.
        end_year (int):     Last fiscal year of the inclusive range.

    Returns:
        List[int]: Sorted list of years containing quarterly rows for the
        requested segment in the given range.
    """
    return list_years_with_quarterly_data(segment_name, start_year, end_year)


@_make_tool
def get_total_net_sales_tool(segment_name: str, year: int) -> float:
    """Aggregate quarterly *net sales* into an annual figure.

    Args:
        segment_name (str): Business segment name.
        year (int):         Fiscal year for which to sum net sales.

    Returns:
        float: Total annual net sales in USD (same units as stored).
    """
    return get_total_net_sales(segment_name, year)


@_make_tool
def get_total_operating_profit_tool(segment_name: str, year: int) -> float:
    """Aggregate quarterly operating profit into an annual figure.

    Args:
        segment_name (str): Business segment name.
        year (int):         Fiscal year for which to sum operating profit.

    Returns:
        float: Total annual operating profit in USD.
    """
    return get_total_operating_profit(segment_name, year)


@_make_tool
def compute_operating_margin_tool(total_net_sales: float, total_operating_profit: float) -> float:
    """Calculate operating margin (%) from annual totals.

    Args:
        total_net_sales (float): Aggregated net-sales value for the year.
        total_operating_profit (float): Aggregated operating-profit value.

    Returns:
        float: Operating margin expressed as a percentage rounded to 1 decimal.
    """
    return compute_operating_margin(total_net_sales, total_operating_profit)


@_make_tool
def calculate_average_tool(values: List[float]) -> float:
    """Return the arithmetic mean of *values*.

    Args:
        values (List[float]): List of numeric values to average.

    Returns:
        float: Mean of the list rounded to one decimal place.
    """
    return calculate_average(values)

# ----------------------------- Distraction tools ----------------------------#

@_make_tool
def get_yearly_summary_metric_tool(segment_name: str, year: int, metric_name: str) -> Optional[float]:
    """Fetch a yearly summary metric (may be missing for some pairs).

    Args:
        segment_name (str): Business segment name.
        year (int):         Fiscal year.
        metric_name (str):  One of ``net_sales``, ``operating_profit`` or
                            ``backlog``.

    Returns:
        Optional[float]: Requested metric value or *None* if unavailable.
    """
    return get_yearly_summary_metric(segment_name, year, metric_name)


@_make_tool
def get_metric_description_tool(metric_name: str) -> str:
    """Return the textual description for a financial metric.

    Args:
        metric_name (str): The metric whose definition is requested.

    Returns:
        str: Human-readable description pulled from the database.
    """
    return get_metric_description(metric_name)


###############################################################################
# Helper to assemble the ToolCallingAgent
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a smolagents ToolCallingAgent wired to our tools.

    Args:
        model_name (str): Name / id of the chat model to use.
        api_key (Optional[str]): API key for the provider (if needed).
        api_base (Optional[str]): Base URL for the API (optional override).

    Returns:
        ToolCallingAgent: Configured agent instance ready for execution.
    """
    tool_objects = [
        list_years_with_quarterly_data_tool,
        get_total_net_sales_tool,
        get_total_operating_profit_tool,
        compute_operating_margin_tool,
        calculate_average_tool,
        # Distraction tools
        get_yearly_summary_metric_tool,
        get_metric_description_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401 – simple CLI wrapper
    """Run the LLM agent on the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run LLM agent on finance QA task.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool calls")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Create and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    answer_text: str = result.output.strip() if isinstance(result.output, str) else str(result.output)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(answer_text)

    # Serialise full run history for debugging – convert Message objects via .dict() when available
    messages_serialised: List[Any] = []
    for m in result.messages:
        try:
            messages_serialised.append(m.dict())  # type: ignore[attr-defined]
        except AttributeError:
            messages_serialised.append(str(m))

    Path(args.output_verbose).write_text(json.dumps({
        "answer": answer_text,
        "messages": messages_serialised,
    }, indent=2))


if __name__ == "__main__":
    main()