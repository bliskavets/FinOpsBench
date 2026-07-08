import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

from smolagents.models import OpenAIModel

try:
    from smolagents import Tool, ToolCallingAgent
except ImportError:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for this script. Install it via `pip install smolagents`."
    )

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_years_with_events,
    get_event_ids_for_year,
    get_event_financials,
    calculate_event_net_loss,
    sum_losses,
    get_yearly_net_loss_from_summary,
    compute_ratio,
    get_average_gross_loss,
    list_event_names_for_year,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Wrap each plain-python helper in a smolagents.Tool decorator
###############################################################################


@_make_tool
def list_all_years_with_events_tool() -> List[int]:
    """Return every calendar year that has at least one recorded catastrophe event."""

    return list_all_years_with_events()


@_make_tool
def get_event_ids_for_year_tool(year: int) -> List[int]:
    """List all catastrophe *event_id* values that occurred in a given year.

    Args:
        year: Calendar year of interest, e.g. ``2010``.

    Returns:
        A list of integer event identifiers.
    """

    return get_event_ids_for_year(year)


@_make_tool
def get_event_financials_tool(event_id: int) -> Tuple[float, float, float]:
    """Fetch the financial numbers for a catastrophe event.

    Args:
        event_id: Identifier obtained from ``get_event_ids_for_year``.

    Returns:
        A tuple ``(gross_loss, recovery_amount, cession_amount)`` – each value
        expressed in millions of USD.
    """

    return get_event_financials(event_id)


@_make_tool
def calculate_event_net_loss_tool(gross: float, recovery: float, cession: float) -> float:
    """Compute the *net* loss for a single catastrophe event.

    Args:
        gross: Gross loss before any reinsurance (millions USD).
        recovery: Amount recovered via event-specific reinsurance (millions USD).
        cession: Amount ceded under corporate programmes (millions USD).

    Returns:
        The net loss rounded to one decimal place (millions USD).
    """

    return calculate_event_net_loss(gross, recovery, cession)


@_make_tool
def sum_losses_tool(losses: List[float]) -> float:
    """Aggregate several numeric loss values into a single total.

    Args:
        losses: A list of loss amounts (millions USD).

    Returns:
        The summed value rounded to one decimal place (millions USD).
    """

    return sum_losses(losses)


@_make_tool
def get_yearly_net_loss_from_summary_tool(year: int) -> float:
    """Retrieve the cached net pre-tax catastrophe loss for a year.

    Args:
        year: Calendar year, e.g. ``2009``.

    Returns:
        Net catastrophe loss for that year (millions USD).
    """

    return get_yearly_net_loss_from_summary(year)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float) -> float:
    """Return ``numerator / denominator`` rounded to two decimal places.

    Args:
        numerator: The dividend (float).
        denominator: The divisor (float – must be non-zero).

    Returns:
        Ratio rounded to two decimals.
    """

    return compute_ratio(numerator, denominator)

###############################################################################
# Optional / distraction tools (exposed; *not* needed for optimal solution)
###############################################################################


@_make_tool
def get_average_gross_loss_tool(year: int) -> float:
    """Return the average *gross* loss per catastrophe event for the year.

    Args:
        year: Calendar year.

    Returns:
        Average gross loss (millions USD).
    """

    return get_average_gross_loss(year)


@_make_tool
def list_event_names_for_year_tool(year: int) -> List[str]:
    """Return the names of the catastrophe events that occurred in the year.

    Args:
        year: Calendar year.

    Returns:
        A list of event names.
    """

    return list_event_names_for_year(year)


# ---------------------------------------------------------------------------
# Construct the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure the smolagents ToolCallingAgent instance."""

    tools = [
        list_all_years_with_events_tool,
        get_event_ids_for_year_tool,
        get_event_financials_tool,
        calculate_event_net_loss_tool,
        sum_losses_tool,
        get_yearly_net_loss_from_summary_tool,
        compute_ratio_tool,
        # decoy tools
        get_average_gross_loss_tool,
        list_event_names_for_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=0,  # keep stdout clean; full trace stored separately
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the catastrophe-loss QA agent with tool-calling capabilities.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for reasoning & tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    answer_str: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(answer_str, encoding="utf-8")

    # Full reasoning/tool-call trace for debugging
    verbose_payload = {
        "answer": answer_str,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
