import argparse
import json
from pathlib import Path
from typing import List, Optional, Dict

# ---------------------------------------------------------------------------
# 3rd-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.tools import tool as _tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for agent execution. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from our augmented tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_reporting_periods,
    get_summary_for_period,
    list_event_dates,
    list_brands_with_impairment_on_date,
    get_impairment_for_brand_on_date,
    aggregate_impairment_on_date,
    get_latest_impairment_for_brand,
)

# ---------------------------------------------------------------------------
# Wrap Python callables as *smolagents* Tools – make sure every docstring has
# a proper **Args** / **Returns** section so that JSON schema generation works.
# ---------------------------------------------------------------------------


@_tool
def list_reporting_periods_tool() -> List[str]:
    """Return every distinct reporting period label in the database.

    Args:
        None

    Returns:
        List[str]: A list of period labels such as ``["Q2-2019", "Q4-2018"]``.
    """
    return list_reporting_periods()


@_tool
def get_summary_for_period_tool(period: str) -> Dict[str, float]:
    """Return the consolidated impairment summary for *period*.

    Args:
        period (str): A reporting-period label, for example ``"Q2-2019"``.

    Returns:
        Dict[str, float]: A dictionary with key ``"total_impairment"`` holding
            the amount (in millions of USD).  If the period is unknown an empty
            dict is returned.
    """
    return get_summary_for_period(period)


@_tool
def list_event_dates_tool() -> List[str]:
    """List all distinct *event dates* with positive impairment charges.

    Args:
        None

    Returns:
        List[str]: ISO-8601 dates (e.g., ``"2018-11-25"``) sorted
            chronologically.
    """
    return list_event_dates()


@_tool
def list_brands_with_impairment_on_date_tool(event_date: str) -> List[str]:
    """List brands that incurred impairments on a specific *event date*.

    Args:
        event_date (str): Date in ``YYYY-MM-DD`` format.

    Returns:
        List[str]: All brand names that recorded a **positive** impairment on
            that date.
    """
    return list_brands_with_impairment_on_date(event_date)


@_tool
def get_impairment_for_brand_on_date_tool(brand: str, event_date: str) -> float:
    """Return the impairment charge for *brand* on *event_date*.

    Args:
        brand (str): Brand name (case-insensitive).
        event_date (str): Date in ``YYYY-MM-DD`` format.

    Returns:
        float: Impairment amount in millions of USD.  Returns ``0.0`` if the
            brand had no impairment on that date.
    """
    return get_impairment_for_brand_on_date(brand, event_date)


@_tool
def aggregate_impairment_on_date_tool(event_date: str) -> float:
    """Sum *all* impairment charges that occurred on *event_date*.

    Args:
        event_date (str): Date in ``YYYY-MM-DD`` format.

    Returns:
        float: Total impairment for that date (millions USD).  ``0.0`` if none.
    """
    return aggregate_impairment_on_date(event_date)


@_tool
def get_latest_impairment_for_brand_tool(brand: str) -> float:
    """Return the most recent impairment charge for *brand*.

    Args:
        brand (str): Brand name (case-insensitive).

    Returns:
        float: Most recent impairment amount (millions USD).  May be ``0.0`` if
            the latest event for the brand had no impairment.
    """
    return get_latest_impairment_for_brand(brand)


# ---------------------------------------------------------------------------
# Helper to build a ready-to-run ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a *smolagents* ToolCallingAgent wired to all finance tools.

    Args:
        model_name (str): Model identifier, e.g. ``"gpt-3.5-turbo-0613"``.
        api_key (Optional[str]): API key for the LLM provider.
        api_base (Optional[str]): Optional alternative base URL.

    Returns:
        ToolCallingAgent: A configured agent ready to ``run(system_prompt)``.
    """

    tools: List[Tool] = [
        list_reporting_periods_tool,
        get_summary_for_period_tool,
        list_event_dates_tool,
        list_brands_with_impairment_on_date_tool,
        get_impairment_for_brand_on_date_tool,
        aggregate_impairment_on_date_tool,
        get_latest_impairment_for_brand_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=8,         # more than enough for this task
        verbosity_level=1,   # low verbosity
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the agent with the provided system prompt and save its answer."""

    parser = argparse.ArgumentParser(description="Run LLM agent to answer impairment question.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's concise answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store agent's reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name for OpenAI / compatible")
    parser.add_argument("--api_key", default=None, help="OpenAI (or compatible) API key")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text().strip()

    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    agent_result = agent.run(system_prompt)
    final_answer: str = str(agent_result.output).strip()

    # Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
