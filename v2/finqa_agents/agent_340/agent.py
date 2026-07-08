import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# 3rd-party – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – the evaluation harness installs deps
    raise ImportError(
        "The 'smolagents' package is required. Install it with\n"
        "    pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic from our augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_companies_by_keyword,
    list_metric_types,
    list_measurement_dates,
    get_metric_value,
    calculate_difference,
    calculate_percentage_return,
)

###############################################################################
# smolagents-compatible wrappers (each MUST have full docstrings with Args)
###############################################################################


@make_tool
def find_companies_by_keyword_tool(keyword: str) -> List[str]:
    """Find company or index names that contain *keyword* (case-insensitive).

    Args:
        keyword: Sub-string to search for inside company/index names.
    Returns:
        Alphabetically-ordered list of matching names.
    """
    return find_companies_by_keyword(keyword)


@make_tool
def list_metric_types_tool(company_name: str) -> List[str]:
    """List all metric types recorded for *company_name*.

    Args:
        company_name: Exact legal name of the company or index in the database.
    Returns:
        List of metric-type strings (e.g., ["cumulative_total", "dividend_yield"].)
    """
    return list_metric_types(company_name)


@make_tool
def list_measurement_dates_tool(company_name: str, metric_type: str) -> List[str]:
    """Return every date for which *company_name* has data for *metric_type*.

    Args:
        company_name: Exact company / index name.
        metric_type: Metric of interest (e.g., "cumulative_total").
    Returns:
        Chronologically-sorted list of ISO date strings (YYYY-MM-DD).
    """
    return list_measurement_dates(company_name, metric_type)


@make_tool
def get_metric_value_tool(company_name: str, metric_type: str, date_iso: str) -> float:
    """Fetch *metric_type* value for *company_name* on *date_iso*.

    Args:
        company_name: Exact company / index name.
        metric_type: Name of the metric (e.g., "cumulative_total").
        date_iso: Date in ISO format YYYY-MM-DD.
    Returns:
        Numeric value (float).
    """
    return get_metric_value(company_name, metric_type, date_iso)


@make_tool
def calculate_difference_tool(first_value: float, second_value: float) -> float:
    """Return *second_value − first_value*.

    Args:
        first_value: Starting numeric value.
        second_value: Ending numeric value.
    Returns:
        Arithmetic difference (float).
    """
    return calculate_difference(first_value, second_value)


# Non-essential helper – potential distraction
@make_tool
def calculate_percentage_return_tool(initial_value: float, final_value: float) -> float:
    """Return percentage change from *initial_value* to *final_value*.

    Args:
        initial_value: Starting numeric amount.
        final_value: Ending numeric amount.
    Returns:
        Percentage change expressed as a float (e.g., 12.3 for +12.3%).
    """
    return calculate_percentage_return(initial_value, final_value)


# ---------------------------------------------------------------------------
# Build ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Construct a ToolCallingAgent wired to the wrappers above."""

    tools: List[Tool] = [
        find_companies_by_keyword_tool,
        list_metric_types_tool,
        list_measurement_dates_tool,
        get_metric_value_tool,
        calculate_difference_tool,
        calculate_percentage_return_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent (tool-calling LLM)")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Where to write the agent's FINAL answer")
    parser.add_argument("--output_verbose", required=True, help="Path to JSON with verbose agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (else env var OPENAI_API_KEY)")
    parser.add_argument("--api_base", default=None, help="Optional custom OpenAI base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # smolagents may return str or an object with .output/.messages depending on version
    if isinstance(result, str):  # In older versions result is just the final answer
        final_answer = result.strip()
        messages_log = []
    else:
        final_answer = str(result.output).strip()
        try:
            messages_log = [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages]
        except Exception:
            messages_log = str(result.messages)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps({"answer": final_answer, "messages": messages_log}, indent=2))


if __name__ == "__main__":
    main()
