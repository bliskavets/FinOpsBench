import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# 1️⃣  Ensure the *augmented* SQLite database exists **before** importing
#     any tool that queries it.  The generator is idempotent.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import create_augmented_database

create_augmented_database()

# ---------------------------------------------------------------------------
# 2️⃣  External dependency – smolagents (light-weight tool-calling framework)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required.  Install it via\n"
        "    pip install smolagents\n"
        "before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# 3️⃣  Domain-specific logic – our *public* tool layer built on top of the DB
# ---------------------------------------------------------------------------
import tools_augmented as t  # alias for brevity

###############################################################################
#                         ╭────────────────────────────────╮                 #
#                         │  WRAPPER FUNCTIONS (TOOLS)    │                 #
#                         ╰────────────────────────────────╯                 #
# Each wrapper adds a well-formed Google-style docstring so that              #
# smolagents can auto-generate a JSON schema for the function.               #
###############################################################################


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return the list of all financial metric names stored in the database.

    Returns:
        A list of metric names available in the database, sorted
        alphabetically.
    """
    return t.list_available_metrics()


@_make_tool
def get_years_for_metric_tool(metric_name: str) -> List[int]:
    """Return every fiscal year that contains data for a specified metric.

    Args:
        metric_name: The name of the financial metric (e.g., "operating_income").

    Returns:
        A sorted list of fiscal years (integers) for which the metric is
        present in the database.
    """
    return t.get_years_for_metric(metric_name)


@_make_tool
def get_metric_value_for_year_tool(metric_name: str, year: int) -> float:
    """Fetch the numeric value of *metric_name* for a given fiscal year.

    Args:
        metric_name: Name of the financial metric to fetch.
        year: Fiscal year whose value is requested (e.g., 2014).

    Returns:
        The metric value as a floating-point number.
    """
    return t.get_metric_value_for_year(metric_name, year)


@_make_tool
def get_metric_values_tool(metric_name: str) -> Dict[int, float]:
    """Return a mapping from year to value for the specified metric.

    Args:
        metric_name: The financial metric whose historical series you want.

    Returns:
        A dictionary mapping each fiscal year (int) to the metric value (float).
    """
    return t.get_metric_values(metric_name)


@_make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float, decimal_places: int = 1) -> str:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value: The later / more recent value.
        old_value: The earlier / baseline value.
        decimal_places: Number of decimal places to include in the formatted
            output (default is 1).

    Returns:
        The percentage change formatted as a string, suffixed with "%"—for
        example "7.0%".
    """
    return t.calculate_percentage_change(new_value, old_value, decimal_places)

# ────────────────────────────────────────────────────────────────────────────
#  Optional: Include decoy tools to increase reasoning search space.  They are
#  **not** required for the optimal solution but remain accessible.
# ────────────────────────────────────────────────────────────────────────────

@_make_tool
def get_segment_revenue_tool(segment_name: str, year: int) -> float:
    """Return revenue for a business segment in a specific fiscal year.

    Args:
        segment_name: Name of the business segment (case-sensitive as stored).
        year: Fiscal year of interest.

    Returns:
        Segment revenue in millions of USD.
    """
    return t.get_segment_revenue(segment_name, year)


@_make_tool
def list_segments_tool() -> List[str]:
    """List all business segments tracked in the database.

    Returns:
        A list of segment names.
    """
    return t.list_segments()


# Aggregate all Tool objects we want to expose to the agent
_TOOL_OBJECTS = [
    list_available_metrics_tool,
    get_years_for_metric_tool,
    get_metric_value_for_year_tool,
    get_metric_values_tool,
    calculate_percentage_change_tool,
    # Distractors
    get_segment_revenue_tool,
    list_segments_tool,
]

###############################################################################
#                            AGENT CONSTRUCTION                               #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Create a smolagents ToolCallingAgent wired to the finance tools.

    Args:
        model_name: Identifier of the chat model (e.g., "gpt-3.5-turbo-0613").
        api_key:    API key for the model provider (if required).
        api_base:   Optional custom API base URL.

    Returns:
        A configured ToolCallingAgent instance ready to run.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=_TOOL_OBJECTS,
        model=model,
        max_steps=10,          # generous budget to explore tools
        verbosity_level=20,    # include detailed traces in the verbose file
        return_full_result=True,
    )

###############################################################################
#                               MAIN ENTRY-POINT                              #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent on the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the tool-augmented QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute the agent
    agent: ToolCallingAgent = build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": result.messages,  # a list of message dicts
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
