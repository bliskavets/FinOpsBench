import argparse
import json
from pathlib import Path
from typing import List, Optional, Any

# ---------------------------------------------------------------------------
# External dependency: smolagents (expected to exist in the evaluation env)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_metrics,
    get_metric_id,
    get_reserve_amount,
    calculate_ratio,
    format_as_percentage,
    get_cedent_risk_rating,
    get_average_open_claims,
)

###############################################################################
# Tool wrappers – every function **must** have a full docstring so that        #
# smolagents can auto-generate a JSON schema for the arguments.                #
###############################################################################

@_make_tool
def search_metrics_tool(keyword: str) -> List[str]:
    """Search reserve metric names.

    Args:
        keyword: Sub-string to look for (case-insensitive).

    Returns:
        A list of metric names that contain *keyword*.
    """
    return search_metrics(keyword)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Translate a metric name into its internal identifier.

    Args:
        metric_name: Exact metric name as stored in the database.

    Returns:
        Numeric metric ID (primary key in the *metrics* table).
    """
    return get_metric_id(metric_name)


@_make_tool
def get_reserve_amount_tool(metric_id: int, year: int) -> float:
    """Fetch a monetary reserve amount.

    Args:
        metric_id: Internal numeric metric identifier.
        year: Fiscal year (e.g., 2011).

    Returns:
        Amount in USD millions for the specified metric and year.
    """
    return get_reserve_amount(metric_id, year)


@_make_tool
def calculate_ratio_tool(numerator: float, denominator: float, decimals: int = 6) -> float:
    """Calculate a ratio.

    Args:
        numerator: Value that forms the numerator of the ratio.
        denominator: Value that forms the denominator of the ratio (must be non-zero).
        decimals: Number of decimal places to round the result to. Defaults to 6.

    Returns:
        The rounded ratio *numerator/denominator*.
    """
    return calculate_ratio(numerator, denominator, decimals)


@_make_tool
def format_as_percentage_tool(ratio: float, decimals: int = 1) -> str:
    """Format a numeric ratio as a percentage string.

    Args:
        ratio: Ratio expressed as a floating-point number (e.g., 0.439).
        decimals: Number of decimal places to include in the formatted percentage. Defaults to 1.

    Returns:
        A human-readable percentage string (e.g., "43.9%").
    """
    return format_as_percentage(ratio, decimals)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – **not needed** for the optimal answer
# ---------------------------------------------------------------------------

@_make_tool
def get_cedent_risk_rating_tool(cedent_name: str) -> Optional[str]:
    """Retrieve the latest risk rating for a cedent (informational only).

    Args:
        cedent_name: Name of the cedent company.

    Returns:
        Risk rating string such as "A" or "BBB", or *None* if not found.
    """
    return get_cedent_risk_rating(cedent_name)


@_make_tool
def get_average_open_claims_tool(metric_name: str, start_year: int, end_year: int) -> float:
    """Average number of open claims over a period (decoy).

    Args:
        metric_name: Reserve metric name.
        start_year: First year in the averaging window (inclusive).
        end_year: Last year in the averaging window (inclusive).

    Returns:
        Average count of open claims for the metric over the given period.
    """
    return get_average_open_claims(metric_name, start_year, end_year)


###############################################################################
# Agent factory                                                                #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a *smolagents* ToolCallingAgent wired to our finance tools.

    Args:
        model_name: LLM model identifier understood by smolagents' OpenAIModel wrapper.
        api_key: OpenAI API key (if required).
        api_base: Alternative base URL for the OpenAI-compatible API endpoint.

    Returns:
        Configured ToolCallingAgent instance.
    """

    tool_objects = [
        search_metrics_tool,
        get_metric_id_tool,
        get_reserve_amount_tool,
        calculate_ratio_tool,
        format_as_percentage_tool,
        get_cedent_risk_rating_tool,
        get_average_open_claims_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,  # enable intermediate trace output
        return_full_result=True,
    )


###############################################################################
# CLI entry-point                                                              #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM-driven agent on the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store the full agent run details")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name for OpenAI API")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt ------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent ------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist results ---------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload: dict[str, Any] = {
        "output": agent_result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
