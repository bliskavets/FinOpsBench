import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as make_tool

# ---------------------------------------------------------------------------
# Domain-specific functions coming from the augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_metric_names,
    get_metric_id,
    list_available_years,
    list_years_for_metric,
    get_year_id,
    get_metric_value,
    percent_change_relative_to_later_year,
    percent_change_relative_to_earlier_year,
    random_financial_fact,
)

# ---------------------------------------------------------------------------
#   Wrap each domain function in a smolagents-compatible @tool decorator
#   Every docstring MUST describe *all* parameters so that smolagents can
#   autogenerate the JSON schema without raising DocstringParsingException.
# ---------------------------------------------------------------------------

@make_tool
def list_metric_names_tool() -> List[str]:
    """Return every financial metric name available in the database."""
    return list_metric_names()


@make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Translate a human-readable metric name into its internal identifier.

    Args:
        metric_name: The exact name of the metric as returned by
            `list_metric_names_tool()` (e.g. "net_revenue").

    Returns:
        Integer primary-key value that uniquely identifies the metric inside
        the database.
    """
    return get_metric_id(metric_name)


@make_tool
def list_available_years_tool() -> List[int]:
    """Return all calendar years for which *any* metric exists in the DB."""
    return list_available_years()


@make_tool
def list_years_for_metric_tool(metric_name: str) -> List[int]:
    """List the calendar years that contain data for a specific metric.

    Args:
        metric_name: The metric whose coverage you would like to inspect.

    Returns:
        A list of integer years (e.g. `[2015, 2016, 2017]`).
    """
    return list_years_for_metric(metric_name)


@make_tool
def get_year_id_tool(year: int) -> int:
    """Convert a calendar year into its internal surrogate key.

    Args:
        year: Four-digit calendar year (e.g. 2017).

    Returns:
        Integer surrogate key (`year_id`) used inside the database schema.
    """
    return get_year_id(year)


@make_tool
def get_metric_value_tool(year_id: int, metric_id: int) -> float:
    """Fetch the numeric value (USD millions) for a metric and year.

    Args:
        year_id: Surrogate key representing a calendar year (see
            `get_year_id_tool`).
        metric_id: Surrogate key representing a financial metric (see
            `get_metric_id_tool`).

    Returns:
        The metric value expressed in millions of U.S. dollars.
    """
    return get_metric_value(year_id, metric_id)


@make_tool
def percent_change_relative_to_later_year_tool(earlier_value: float, later_value: float) -> float:
    """Compute % change using the *later* year's value as denominator.

    Args:
        earlier_value: Numeric value for the earlier year.
        later_value: Numeric value for the later year (denominator).

    Returns:
        Percentage change computed as `(earlier_value − later_value) / later_value × 100`.
    """
    return percent_change_relative_to_later_year(earlier_value, later_value)


@make_tool
def percent_change_relative_to_earlier_year_tool(earlier_value: float, later_value: float) -> float:
    """Compute % change using the *earlier* year's value as denominator.

    Args:
        earlier_value: Numeric value for the earlier year (denominator).
        later_value: Numeric value for the later year.

    Returns:
        Percentage change computed as `(later_value − earlier_value) / earlier_value × 100`.
    """
    return percent_change_relative_to_earlier_year(earlier_value, later_value)


@make_tool
def random_financial_fact_tool() -> str:
    """Return a random, interesting—but irrelevant—finance fact."""
    return random_financial_fact()


# Toolbox provided to the LLM agent
TOOLS = [
    list_metric_names_tool,
    get_metric_id_tool,
    list_available_years_tool,
    list_years_for_metric_tool,
    get_year_id_tool,
    get_metric_value_tool,
    percent_change_relative_to_later_year_tool,
    percent_change_relative_to_earlier_year_tool,
    random_financial_fact_tool,
]


# ---------------------------------------------------------------------------
# Helper to build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to our toolbox.

    Args:
        model_name: Identifier of the chat model (e.g. "gpt-3.5-turbo-0613").
        api_key: API key for the model provider (if required).
        api_base: Optional custom base URL for the API endpoint.

    Returns:
        A configured `ToolCallingAgent` instance ready to run.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# Command-line interface
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial-analysis LLM agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store the full interaction trace")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    answer_str: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(answer_str, encoding="utf-8")

    # smolagents returns `ChatMessage` objects that are JSON-serialisable via
    # `.to_dict()`.  Ensure everything in the trace is serialised cleanly.
    def _serialise_message(m: Any):
        return m.to_dict() if hasattr(m, "to_dict") else str(m)

    verbose_payload = {
        "output": run_result.output,
        "messages": [_serialise_message(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
