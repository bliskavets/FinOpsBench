import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – required in the eval env
    raise SystemExit(
        "The `smolagents` package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented toolbox)
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_metrics,
    get_metric_description,
    list_years_for_metric,
    get_metric_value,
    calculate_percentage_change,
    format_as_percentage,
    get_consolidated_revenue,  # ← intentionally a decoy
)

###############################################################################
# Wrapping helper functions into *smolagents* tools
###############################################################################


@_tool
def search_metrics_tool(keyword: str) -> List[str]:
    """Return metric codes whose description contains *keyword*.

    Args:
        keyword: Sub-string to look for inside metric descriptions (case-insensitive).

    Returns:
        A list of matching metric codes sorted alphabetically.
    """

    return search_metrics(keyword)


@_tool
def get_metric_description_tool(metric_code: str) -> str:
    """Fetch the human-readable description of *metric_code*.

    Args:
        metric_code: A short code (e.g., "EQ_REV").

    Returns:
        The description saved in the *metrics* table for that code.
    """

    return get_metric_description(metric_code)


@_tool
def list_years_for_metric_tool(metric_code: str) -> List[int]:
    """List years for which *metric_code* contains data.

    Args:
        metric_code: Metric identifier (e.g., "EQ_REV").

    Returns:
        A sorted list of integer years, e.g., [2000, 2001, 2002].
    """

    return list_years_for_metric(metric_code)


@_tool
def get_metric_value_tool(metric_code: str, year: int) -> float:
    """Retrieve the numeric value (USD millions) for (*metric_code*, *year*).

    Args:
        metric_code: Metric identifier.
        year: Calendar year.

    Returns:
        The value stored in the database expressed in millions of USD.
    """

    return get_metric_value(metric_code, year)


@_tool
def calculate_percentage_change_tool(original_value: float, new_value: float) -> int:
    """Calculate the percent change from *original_value* to *new_value*.

    Args:
        original_value: Baseline number (e.g., 6147).
        new_value:     New number to compare against the baseline (e.g., 2832).

    Returns:
        The percentage change rounded to the nearest integer.  Negative → decline.
    """

    return calculate_percentage_change(original_value, new_value)


@_tool
def format_as_percentage_tool(value: float) -> str:
    """Format *value* as a human-readable percentage string.

    Args:
        value: Numeric value such as -54.

    Returns:
        A string representation like "-54%".
    """

    return format_as_percentage(value)


###############################################################################
# Decoy – not needed for the optimal solution but exposed nonetheless
###############################################################################


@_tool
def get_consolidated_revenue_tool(year: int) -> float:
    """Return *consolidated* company revenue for *year* (distractor).

    Args:
        year: Calendar year requested.

    Returns:
        Consolidated revenue (USD millions) – **not** required for the task.
    """

    return get_consolidated_revenue(year)


# ---------------------------------------------------------------------------
# Helper to build the agent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Assemble and return a *smolagents* ToolCallingAgent wired to our tools."""

    tools = [
        search_metrics_tool,
        get_metric_description_tool,
        list_years_for_metric_tool,
        get_metric_value_tool,
        calculate_percentage_change_tool,
        format_as_percentage_tool,
        get_consolidated_revenue_tool,  # decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=15,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point – run the agent and store outputs
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the LLM-powered agent given a system prompt file and produce outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File that will contain the agent's FINAL answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with full agent reasoning / tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI-compatible chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Optional OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 3️⃣  Persist results
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Persist verbose output for debugging
    try:
        result_json = json.loads(result.model_dump_json())  # type: ignore[attr-defined]
    except AttributeError:
        result_json = {"output": result.output, "messages": str(result.messages)}
    Path(args.output_verbose).write_text(json.dumps(result_json, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
