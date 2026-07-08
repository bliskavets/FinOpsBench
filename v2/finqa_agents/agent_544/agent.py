import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# External dependencies – smolagents is expected to be available at runtime
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented tool-set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_metric_id,
    get_year_id,
    get_financing_amount,
    compute_ratio,
    list_metrics,
    get_total_adjustments,
)

###############################################################################
# Tool wrappers – every docstring MUST document parameters so that smolagents
#                 can auto-generate JSON schemas without errors.
###############################################################################


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Return the surrogate *id* for the given metric.

    Args:
        metric_name: Name of the metric (case-insensitive), e.g. "securities borrowed".

    Returns:
        Integer primary-key id corresponding to *metric_name* in the database.
    """
    return get_metric_id(metric_name)


@_make_tool
def get_year_id_tool(report_year: int) -> int:
    """Resolve the calendar *year* to its internal id.

    Args:
        report_year: Four-digit calendar year, e.g. 2010.

    Returns:
        Integer primary-key id for *report_year*.
    """
    return get_year_id(report_year)


@_make_tool
def get_financing_amount_tool(metric_id: int, year_id: int) -> float:
    """Fetch the disclosed amount (in millions) for the specified metric/year.

    Args:
        metric_id: Surrogate id obtained via ``get_metric_id_tool``.
        year_id:   Surrogate id obtained via ``get_year_id_tool``.

    Returns:
        Amount in *millions* of USD for the (metric, year) combination.
    """
    return get_financing_amount(metric_id, year_id)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float, decimals: int = 2) -> float:
    """Compute ``numerator / denominator`` rounded to *decimals* places.

    Args:
        numerator:   Value that will appear on the top of the fraction.
        denominator: Value that will appear on the bottom of the fraction. Must be non-zero.
        decimals:    Number of decimal places to round the result to (default: 2).

    Returns:
        Rounded ratio.
    """
    return compute_ratio(numerator, denominator, decimals)


# -------------------------- supplementary / distractor -----------------------


@_make_tool
def list_metrics_tool(category: Optional[str] = None) -> List[str]:  # type: ignore[override]
    """List active metric names.

    Args:
        category: Optional category filter, e.g. "financing". If *None*, returns all.

    Returns:
        A list of metric names sorted alphabetically.
    """
    return list_metrics(category)


@_make_tool
def get_total_adjustments_tool(metric_id: int, year_id: int) -> float:
    """Sum accounting adjustments for the specified metric/year pair.

    Args:
        metric_id: Surrogate metric id.
        year_id:   Surrogate year id.

    Returns:
        Total adjustments (may be negative) expressed in USD millions.
    """
    return get_total_adjustments(metric_id, year_id)

###############################################################################
# Agent factory
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *ToolCallingAgent* wired to the above wrappers."""

    tools = [
        get_metric_id_tool,
        get_year_id_tool,
        get_financing_amount_tool,
        compute_ratio_tool,
        list_metrics_tool,
        get_total_adjustments_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,  # emit reasoning & tool calls
        return_full_result=True,
    )

###############################################################################
# CLI entry-point
###############################################################################

def main():  # noqa: D401
    """Run the agent on the provided system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Financial QA agent runner (smolagents)")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model ID (OpenAI compatible)")
    parser.add_argument("--api_key", default=None, help="API key for the chat model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store agent reasoning & tool calls")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(agent_result.output.strip())

    verbose_payload = {
        "output": agent_result.output,
        "messages": agent_result.messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()