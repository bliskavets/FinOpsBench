import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents ------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – evaluation harness will install
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "    pip install smolagents\n" + str(exc)
    )

# ---------------------------------------------------------------------------
# Domain-specific tools imported from our augmented environment
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_customer_segments as _list_customer_segments,
    get_segment_id as _get_segment_id,
    list_available_years as _list_available_years,
    get_year_id as _get_year_id,
    get_containerboard_volume as _get_containerboard_volume,
    calculate_absolute_difference as _calculate_absolute_difference,
    # Distractors – keep to enlarge action space
    get_financial_metric as _get_financial_metric,
    list_production_facilities as _list_production_facilities,
)

# ===========================================================================
# Helper: wrap every function with `@_tool` so the LLM can invoke it
# ===========================================================================


@_tool
def list_customer_segments() -> List[str]:
    """Return all customer-segment names stored in the database."""

    return _list_customer_segments()


@_tool
def get_segment_id(segment_name: str) -> int:
    """Translate a customer-segment *name* into its internal identifier.

    Args:
        segment_name (str): Human-readable name of the customer segment
            (e.g. "external domestic and export customers").

    Returns:
        int: Surrogate key used inside the database for this segment.
    """

    return _get_segment_id(segment_name)


@_tool
def list_available_years() -> List[int]:
    """Return the list of fiscal years for which any data exists."""

    return _list_available_years()


@_tool
def get_year_id(year: int) -> int:
    """Convert a fiscal *year* into the internal ``year_id`` surrogate.

    Args:
        year (int): Fiscal year (e.g. ``2003``).

    Returns:
        int: Surrogate primary-key representing that fiscal year.
    """

    return _get_year_id(year)


@_tool
def get_containerboard_volume(year_id: int, segment_id: int) -> int:
    """Return containerboard sales volume (in tons) for the given keys.

    Args:
        year_id (int): Surrogate key of the fiscal year (see ``get_year_id``).
        segment_id (int): Surrogate key of the customer segment (see ``get_segment_id``).

    Returns:
        int: Volume of containerboard sold (tons).
    """

    return _get_containerboard_volume(year_id, segment_id)


@_tool
def calculate_absolute_difference(a: int | float, b: int | float) -> int | float:
    """Return the absolute difference ``|a − b|``.

    Args:
        a (int | float): First numerical value.
        b (int | float): Second numerical value.

    Returns:
        int | float: Absolute value of the difference between *a* and *b*.
    """

    return _calculate_absolute_difference(a, b)


# ---------------------------------------------------------------------------
# Distractor tools – not required for the optimal plan
# ---------------------------------------------------------------------------


@_tool
def get_financial_metric(year: int, metric_name: str) -> float:
    """Return a *financial metric* value (decoy function).

    Args:
        year (int): Fiscal year.
        metric_name (str): Name of the metric.

    Returns:
        float: Metric value.
    """

    return _get_financial_metric(year, metric_name)


@_tool
def list_production_facilities() -> List[str]:
    """Return names of production facilities (decoy function)."""

    return _list_production_facilities()


# ===========================================================================
# Factory that constructs the ToolCallingAgent
# ===========================================================================

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* with all tools bound."""

    tool_set = [
        list_customer_segments,
        get_segment_id,
        list_available_years,
        get_year_id,
        get_containerboard_volume,
        calculate_absolute_difference,
        # Noise
        get_financial_metric,
        list_production_facilities,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_set,
        model=llm,
        max_steps=12,
        verbosity_level=0,  # keep stdout clean; reasoning stored separately
        return_full_result=True,
    )


# ===========================================================================
# CLI entry-point
# ===========================================================================

def main() -> None:  # noqa: D401
    """Run the agent on the provided system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the containerboard QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the full agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = str(run_result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    trace: dict[str, Any] = {
        "answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(trace, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
