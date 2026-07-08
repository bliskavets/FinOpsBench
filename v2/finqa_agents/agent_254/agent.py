import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – the evaluation harness is expected to provide this.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for agent execution. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions coming from our augmented toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_metrics,
    get_metric_description,
    get_available_years_for_metric,
    get_consolidated_metric_value,
    get_segment_metric_value,
    calculate_delta,
)

###############################################################################
# Tool wrappers (decorated so the LLM can invoke them)                        #
###############################################################################


@_make_tool
def list_all_metrics_tool() -> List[str]:
    """Return every canonical metric keyword stored in the finance database.

    Returns
    -------
    List[str]
        A list containing the canonical metric names (e.g. ``"inventory"``).
    """

    return list_all_metrics()


@_make_tool
def get_metric_description_tool(metric_name: str) -> str:
    """Fetch a plain-English explanation for a metric keyword.

    Args:
        metric_name: The canonical metric name whose description is requested,
            for example ``"cash_cash_equivalents_and_short_term_investments"``.

    Returns:
        str: A human-readable description of the metric.
    """

    return get_metric_description(metric_name)


@_make_tool
def get_available_years_for_metric_tool(metric_name: str) -> List[int]:
    """List fiscal years for which consolidated data exists for *metric_name*.

    Args:
        metric_name: Canonical metric name (see ``list_all_metrics_tool``).

    Returns:
        List[int]: Sorted list of fiscal years, e.g. ``[2006, 2007, 2008]``.
    """

    return get_available_years_for_metric(metric_name)


@_make_tool
def get_consolidated_metric_value_tool(year: int, metric_name: str) -> int:
    """Return the company-wide value (in millions USD) for *metric_name* in *year*.

    Args:
        year: Fiscal year of interest (e.g. ``2008``).
        metric_name: Canonical metric name (see ``list_all_metrics_tool``).

    Returns:
        int: The value recorded in the database expressed in millions of U.S. dollars.
    """

    return get_consolidated_metric_value(year, metric_name)


@_make_tool
def get_segment_metric_value_tool(segment_name: str, year: int, metric_name: str) -> int:
    """Return the value of *metric_name* for a specific geographical segment.

    Args:
        segment_name: Name of the segment (e.g. ``"Americas"``).
        year: Fiscal year (e.g. ``2008``).
        metric_name: Canonical metric name.

    Returns:
        int: Value (millions USD) for the given (segment, year, metric) triple.
    """

    return get_segment_metric_value(segment_name, year, metric_name)


@_make_tool
def calculate_delta_tool(value_later: int, value_earlier: int) -> int:
    """Compute a simple difference: *value_later – value_earlier*.

    Args:
        value_later: The numeric value for the later period.
        value_earlier: The numeric value for the earlier period.

    Returns:
        int: The arithmetic difference.
    """

    return calculate_delta(value_later, value_earlier)


# The list of tools exposed to the LLM
TOOLS = [
    list_all_metrics_tool,
    get_metric_description_tool,
    get_available_years_for_metric_tool,
    get_consolidated_metric_value_tool,
    get_segment_metric_value_tool,
    calculate_delta_tool,
]

###############################################################################
# Helper – construct a ToolCallingAgent                                      #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a *smolagents* ``ToolCallingAgent`` wired to our finance tools.

    Args:
        model_name: Chat-completion model identifier understood by the provider.
        api_key: Provider API key.
        api_base: Alternative base URL for non-OpenAI-hosted endpoints.

    Returns:
        ToolCallingAgent: Ready-to-run agent instance.
    """

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=TOOLS,
        model=llm,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )


###############################################################################
# CLI entry-point                                                            #
###############################################################################

def main() -> None:  # noqa: D401
    """Execute the agent on the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name for the chat completion API")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model provider")
    parser.add_argument("--api_base", default=None, help="Override base URL for non-OpenAI endpoints")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ---------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # ---------------------------------------------------------------------
    # 2️⃣  Build & run the agent
    # ---------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = agent_result.output.strip()

    # ---------------------------------------------------------------------
    # 3️⃣  Persist outputs (plain answer + verbose trace)
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    # Convert messages to string representation for JSON serialisation
    verbose_payload = {
        "output": final_answer,
        "messages": [str(msg) for msg in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
