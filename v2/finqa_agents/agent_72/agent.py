import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# External dependencies (smolagents)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation infra will have it
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific toolbox (thin wrappers around tools_augmented.py functions)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_segments,
    get_metric_value,
    get_operating_profit,
    compute_growth_rate,
    get_net_sales,
    get_research_expense,
    get_metric_time_series,
)

###############################################################################
# Tool declarations – each wrapped with the @tool decorator so that the agent #
# can invoke them through the OpenAI function-calling interface.              #
###############################################################################

@_make_tool
def list_available_segments_tool() -> List[str]:
    """Return a list of all business-segment codes present in the database.

    Returns:
        List[str]: A list of segment codes (e.g., ["AER", "MFC", "MST"].)
    """
    return list_available_segments()


@_make_tool
def get_metric_value_tool(segment_code: str, metric_name: str, year: int) -> float:
    """Fetch the numeric value of *metric_name* for *segment_code* in *year*.

    Args:
        segment_code (str): Abbreviation of the business segment (e.g., "MST").
        metric_name  (str): Name of the metric such as "operating_profit".
        year         (int): Fiscal year to query (e.g., 2012).

    Returns:
        float: The requested metric value.
    """
    return get_metric_value(segment_code, metric_name, year)


@_make_tool
def get_operating_profit_tool(segment_code: str, year: int) -> float:
    """Convenience helper that returns the operating profit for a segment/year.

    Args:
        segment_code (str): Business-segment code (e.g., "MST").
        year         (int): Fiscal year (e.g., 2012).

    Returns:
        float: Operating-profit value (in millions of USD).
    """
    return get_operating_profit(segment_code, year)


@_make_tool
def compute_growth_rate_tool(current_value: float, previous_value: float) -> str:
    """Compute the year-over-year growth rate between two numeric values.

    Args:
        current_value  (float): Value for the current period (numerator).
        previous_value (float): Value for the prior period (denominator).

    Returns:
        str: Growth rate formatted as a percentage with one decimal (e.g., "14.3%").
    """
    return compute_growth_rate(current_value, previous_value)


# -----------------------------  Distractor tools  ---------------------------

@_make_tool
def get_net_sales_tool(segment_code: str, year: int) -> float:
    """Return *net sales* for the given segment and year (not needed to solve the task).

    Args:
        segment_code (str): Business-segment code.
        year         (int): Fiscal year.

    Returns:
        float: Net-sales figure (in millions USD).
    """
    return get_net_sales(segment_code, year)


@_make_tool
def get_research_expense_tool(segment_code: str, year: int) -> float:
    """Return research-and-development expense (purely a distractor metric).

    Args:
        segment_code (str): Business-segment code.
        year         (int): Fiscal year.

    Returns:
        float: R&D expense (in millions USD).
    """
    return get_research_expense(segment_code, year)


@_make_tool
def get_metric_time_series_tool(segment_code: str, metric_name: str) -> Dict[int, float]:
    """Return an entire time series (year → value) for *metric_name*.

    Args:
        segment_code (str): Business-segment code.
        metric_name  (str): Metric to retrieve (e.g., "backlog_year_end").

    Returns:
        Dict[int, float]: Mapping from fiscal year to metric value.
    """
    return get_metric_time_series(segment_code, metric_name)

###############################################################################
# Agent factory                                                               #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired up with all declared tools.

    Args:
        model_name (str): Name/id of the OpenAI chat model.
        api_key    (str, optional): OpenAI API key.
        api_base   (str, optional): Alternative OpenAI base URL (for Azure etc.).

    Returns:
        ToolCallingAgent: Fully configured agent ready to receive a system prompt.
    """
    tools = [
        list_available_segments_tool,
        get_metric_value_tool,
        get_operating_profit_tool,
        compute_growth_rate_tool,
        get_net_sales_tool,          # distractor
        get_research_expense_tool,   # distractor
        get_metric_time_series_tool, # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        return_full_result=True,
        verbosity_level=0,
    )

###############################################################################
# CLI wrapper                                                                 #
###############################################################################

def main() -> None:  # noqa: D401
    """Execute the agent on the provided system prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Run the financial-QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning and tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = run_result.output  # type: ignore[attr-defined]
    messages: List[Any] = run_result.messages  # type: ignore[attr-defined]

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer.strip())
    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": [str(m) for m in messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
