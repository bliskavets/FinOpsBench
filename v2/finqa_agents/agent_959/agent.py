import argparse
import json
from pathlib import Path
from typing import Any, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Third-party dependency -----------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – available in eval image
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n               `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic (augmented toolbox) ----------------------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_segments,
    list_metrics_for_segment,
    get_available_years_for_metric,
    get_metric_value,
    calculate_growth_rate,
    list_contract_awards,
    get_total_award_value,
)

###############################################################################
#                         Tool-wrapper definitions                            #
###############################################################################


@_make_tool
def list_all_segments_tool() -> List[str]:
    """Return every business-segment name stored in the synthetic database.

    Returns:
        List[str]: A lexicographically sorted list of segment names such as
        ``["Ingalls", "Newport News", "Technical Solutions", ...]``.
    """

    return list_all_segments()


@_make_tool
def list_metrics_for_segment_tool(segment: str) -> List[str]:
    """List the financial metrics recorded for a given business segment.

    Args:
        segment (str): Exact name of the segment, e.g. ``"Technical Solutions"``.

    Returns:
        List[str]: All metric identifiers available for that segment, ordered
        alphabetically (e.g. ``["backlog", "operating_income", "revenue"]``).
    """

    return list_metrics_for_segment(segment)


@_make_tool
def get_available_years_for_metric_tool(segment: str, metric: str) -> List[int]:
    """Return fiscal years for which a metric exists for *segment*.

    Args:
        segment (str): Segment to inspect – e.g. ``"Technical Solutions"``.
        metric (str): Metric name – e.g. ``"operating_income"``.

    Returns:
        List[int]: Sorted list of fiscal-year integers such as ``[2016, 2017, 2018]``.
    """

    return get_available_years_for_metric(segment, metric)


@_make_tool
def get_metric_value_tool(segment: str, metric: str, year: int) -> float:
    """Fetch the numeric value (in millions USD) for *(segment, metric, year)*.

    Args:
        segment (str): Segment name.
        metric (str): Metric identifier.
        year (int): Fiscal year of interest.

    Returns:
        float: The value expressed in **millions** of USD.
    """

    return get_metric_value(segment, metric, year)


@_make_tool
def calculate_growth_rate_tool(previous_value: float, current_value: float, precision: int = 1) -> str:
    """Calculate percentage growth from *previous_value* to *current_value*.

    Args:
        previous_value (float): Baseline value.
        current_value (float): Current value.
        precision (int, optional): Decimal places to keep. Defaults to ``1``.

    Returns:
        str: Growth rate formatted like ``"52.4%"``.
    """

    return calculate_growth_rate(previous_value, current_value, precision)


# ------------------------- Distractor (non-essential) tools -----------------


@_make_tool
def list_contract_awards_tool(segment: str, year: Optional[int] = None) -> List[Tuple[str, float]]:
    """Return contract-award tuples – a decoy helper.

    Args:
        segment (str): Business segment name.
        year (int, optional): If provided, filter by award year.

    Returns:
        List[Tuple[str, float]]: Each tuple is ``(contract_name, value_billion)``.
    """

    return list_contract_awards(segment, year)


@_make_tool
def get_total_award_value_tool(segment: str, year: Optional[int] = None) -> float:
    """Aggregate value of contract awards for *segment* (decoy helper).

    Args:
        segment (str): Segment name.
        year (int, optional): Limit aggregation to a single fiscal year.

    Returns:
        float: Total award value expressed in **billions** of USD.
    """

    return get_total_award_value(segment, year)


###############################################################################
#                           Agent construction                                #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent wired to our toolbox.

    Args:
        model_name (str): Chat-model identifier (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key (str | None): Provider API key.
        api_base (str | None): Custom API endpoint base.

    Returns:
        ToolCallingAgent: Ready-to-use agent instance.
    """

    tools = [
        list_all_segments_tool,
        list_metrics_for_segment_tool,
        get_available_years_for_metric_tool,
        get_metric_value_tool,
        calculate_growth_rate_tool,
        list_contract_awards_tool,  # distractor
        get_total_award_value_tool,  # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=1,  # concise stdout – full reasoning saved separately
        return_full_result=True,
    )


###############################################################################
#                           Utility helpers                                   #
###############################################################################

def _serialize_message(msg: Any) -> Any:
    """Ensure *msg* is JSON-serialisable for verbose output."""

    if hasattr(msg, "to_dict"):
        return msg.to_dict()
    try:
        json.dumps(msg)  # type: ignore[arg-type]
        return msg
    except TypeError:
        return str(msg)


###############################################################################
#                                 CLI entry-point                             #
###############################################################################

def main() -> None:
    """Run the LLM agent and persist both answer and verbose trace."""

    parser = argparse.ArgumentParser(description="LLM agent runner – synthetic finance QA task")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Path to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model to employ")
    parser.add_argument("--api_key", default=None, help="Provider API key")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(agent_result.output.strip())

    verbose_payload = {
        "final_output": agent_result.output,
        "messages": [_serialize_message(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()