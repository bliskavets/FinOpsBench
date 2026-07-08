import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents -------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – provided in eval env
    raise ImportError(
        "The 'smolagents' package is required to run the agent.\n"
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions -------------------------------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_metrics,
    list_years_for_metric,
    list_metric_sources,
    get_metric_value,
    compute_percent_change,
    fetch_random_financial_note,
)

################################################################################
# Wrap low-level functions as LLM-callable *tools* -----------------------------
################################################################################


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return every metric name recorded in the finance database.

    Returns:
        List[str]: All metric names sorted alphabetically.
    """
    return list_available_metrics()


@_make_tool
def list_years_for_metric_tool(metric_name: str) -> List[int]:
    """List fiscal years with at least one entry for *metric_name*.

    Args:
        metric_name (str): Exact name of the metric whose coverage you want to
            inspect (e.g., "non_operating_income_expense_gaap").

    Returns:
        List[int]: Chronologically-sorted fiscal years for which the metric has
            data.
    """
    return list_years_for_metric(metric_name)


@_make_tool
def list_metric_sources_tool(metric_name: str, year: int) -> List[str]:
    """Show data sources that reported *metric_name* for a given *year*.

    Args:
        metric_name (str): Metric you are interested in.
        year (int): Fiscal year (e.g., 2010).

    Returns:
        List[str]: Distinct source labels such as "10K", "PressRelease", etc.
    """
    return list_metric_sources(metric_name, year)


@_make_tool
def get_metric_value_tool(metric_name: str, year: int, source: str) -> float:
    """Fetch the numeric value (in millions USD) for (*metric_name*, *year*, *source*).

    Args:
        metric_name (str): Name of the financial metric.
        year (int): Fiscal year requested.
        source (str): Data source label returned by ``list_metric_sources``.

    Returns:
        float: Value expressed in millions of U.S. dollars.
    """
    return get_metric_value(metric_name, year, source)


@_make_tool
def compute_percent_change_tool(old_value: float, new_value: float) -> float:
    """Calculate percent change from *old_value* to *new_value*.

    Args:
        old_value (float): Starting value.
        new_value (float): Ending value.

    Returns:
        float: Percent change computed as ``((new − old)/|old|) * 100``.
    """
    return compute_percent_change(old_value, new_value)


@_make_tool
def fetch_random_financial_note_tool(metric_name: str) -> str:
    """Return a random explanatory note attached to *metric_name* (distractor).

    Args:
        metric_name (str): Metric for which to retrieve an explanatory note.

    Returns:
        str: One randomly-selected note string.
    """
    return fetch_random_financial_note(metric_name)


################################################################################
# Helper to build the ToolCallingAgent ----------------------------------------
################################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and configure the ToolCallingAgent wired to our tools."""

    tools = [
        list_available_metrics_tool,
        list_years_for_metric_tool,
        list_metric_sources_tool,
        get_metric_value_tool,
        compute_percent_change_tool,
        fetch_random_financial_note_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=1,
        return_full_result=True,
    )


################################################################################
# CLI entry-point -------------------------------------------------------------
################################################################################

def _serialize_iterable(iterable):
    """Convert possibly non-JSON-serialisable objects inside *iterable* to str."""
    return [str(item) for item in iterable] if iterable is not None else None


def main() -> None:  # noqa: D401 – imperative entry-point
    """Run the LLM-powered agent with the provided system prompt."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name (OpenAI-style)")
    parser.add_argument("--api_key", default=None, help="API key for the chat model")
    parser.add_argument("--api_base", default=None, help="Alternative base URL for the chat model")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist plain-text answer
    Path(args.output).write_text(final_answer)

    # 4️⃣  Serialize verbose payload safely
    verbose_payload = {
        "output": final_answer,
        "messages": _serialize_iterable(getattr(agent_result, "messages", None)),
        "tool_calls": _serialize_iterable(getattr(agent_result, "tool_calls", None)),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()