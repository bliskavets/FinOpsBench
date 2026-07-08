import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict, Any

# ---------------------------------------------------------------------------
# External dependency – the "smolagents" toolkit.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – evaluation image ships with dependency
    raise ImportError(
        "The 'smolagents' package is required but is not installed. Install it with 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our *augmented* toolset.
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id,
    list_available_metrics,
    get_metric_value,
    get_metric_values_range,
    calculate_percentage_change,
    format_percentage,
    compute_average_metric,
)

###############################################################################
# 1️⃣  Wrap each underlying helper with the @tool decorator so that the LLM is
#     allowed to invoke it.  The wrappers MUST have fully-formed Google-style
#     doc-strings that document *all* parameters — this is required by the
#     `smolagents` JSON-schema generator.
###############################################################################

@_tool
def get_company_id_tool(company_name: str) -> Optional[int]:
    """Return Humana's internal identifier.

    Args:
        company_name: The exact name of the company (e.g. "Humana Inc.").

    Returns:
        The internal numeric identifier for *company_name* if the company is
        present in the database; otherwise **None**.
    """
    return get_company_id(company_name)


@_tool
def list_available_metrics_tool(company_name: str) -> List[str]:
    """List all metric names recorded for a company.

    Args:
        company_name: The company whose metrics you wish to inspect.

    Returns:
        A list of metric names (strings) available for *company_name* sorted
        alphabetically. An empty list means the company has no metrics.
    """
    return list_available_metrics(company_name)


@_tool
def get_metric_value_tool(company_name: str, metric_name: str, year: int) -> Optional[float]:
    """Fetch a single numeric metric observation.

    Args:
        company_name: The company for which to retrieve the metric.
        metric_name:  The metric's canonical name (case-sensitive).
        year:         Calendar year of interest (e.g. 2007).

    Returns:
        The metric value as a float, or **None** if the specific record does
        not exist.
    """
    return get_metric_value(company_name, metric_name, year)


@_tool
def get_metric_values_range_tool(
    company_name: str, metric_name: str, start_year: int, end_year: int
) -> List[tuple]:
    """Return a series of yearly metric values.

    Args:
        company_name: The company whose metric you want.
        metric_name:  Metric name to query.
        start_year:   First year in the inclusive range.
        end_year:     Last year in the inclusive range.

    Returns:
        A list of ``(year, value)`` tuples sorted by *year* ascending.  The list
        may be empty if no data exists for the requested window.
    """
    return get_metric_values_range(company_name, metric_name, start_year, end_year)


@_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute percentage change between two values.

    Args:
        old_value: The original numeric value (denominator).
        new_value: The updated numeric value (numerator).

    Returns:
        Percentage change computed as ``(new − old) / old × 100``.
    """
    return calculate_percentage_change(old_value, new_value)


@_tool
def format_percentage_tool(value: float, decimals: int = 2) -> str:
    """Format a float as a percentage string.

    Args:
        value:     The numeric percentage (e.g. 16.974).
        decimals:  How many digits after the decimal point (default = 2).

    Returns:
        A human-readable string such as "16.97%".
    """
    return format_percentage(value, decimals)


# A deliberately distracting helper – not needed for the optimal solution.
@_tool
def compute_average_metric_tool(company_name: str, metric_name: str, start_year: int, end_year: int) -> Optional[float]:
    """Compute an average metric over a period.

    Args:
        company_name: Target company.
        metric_name:  Metric to average.
        start_year:   First year in the inclusive range.
        end_year:     Last year in the inclusive range.

    Returns:
        Arithmetic mean of the metric across the span, or **None** if no rows
        match.  Provided mainly as a decoy tool.
    """
    return compute_average_metric(company_name, metric_name, start_year, end_year)

###############################################################################
# 2️⃣  Agent factory.
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
    max_steps: int = 10,
) -> ToolCallingAgent:
    """Construct and return a ToolCallingAgent wired to the wrappers above."""

    tool_objects = [
        get_company_id_tool,
        list_available_metrics_tool,
        get_metric_value_tool,
        get_metric_values_range_tool,
        calculate_percentage_change_tool,
        format_percentage_tool,
        compute_average_metric_tool,  # distraction
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=max_steps,
        verbosity_level=20,       # Print tool calls & reasoning for debugging
        return_full_result=True,  # We want both final answer and trace
    )

###############################################################################
# 3️⃣  Command-line interface.
###############################################################################

def main() -> None:  # noqa: D401 – imperative mood
    """Run the LLM agent with the supplied system prompt and store outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt text.
    # ------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ------------------------------------------------------------------
    # 2️⃣  Build agent and execute.
    # ------------------------------------------------------------------
    agent = build_agent(
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )

    result = agent.run(system_prompt)

    final_answer: str = str(result.output).strip()

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs for the evaluation harness.
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": result.messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()