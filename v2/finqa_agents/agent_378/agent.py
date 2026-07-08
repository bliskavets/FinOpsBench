import argparse
import json
from pathlib import Path
from typing import List, Optional, Any

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – evaluated environment must include smolagents
    raise ImportError(
        "The 'smolagents' package is required for agent execution. Install via 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions that actually hit the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_metrics,
    get_metric_id,
    get_metric_value_by_id,
    get_rate_adjustment,
    list_economic_series_for_year,
    get_economic_figure,
)

###############################################################################
#                         ──  WRAP PYTHON FUNCTIONS  ──                       #
#   smolagents needs JSON-schematised descriptions of every tool.  The        #
#   easiest way to satisfy the requirement is to provide Google-style         #
#   docstrings with explicit *Args* / *Returns* sections for **all**          #
#   parameters.                                                               #
###############################################################################

@make_tool
def list_available_metrics_tool() -> List[str]:
    """Return all metric names stored in the finance database.

    Returns:
        List[str]: Alphabetically-sorted list such as ``["coupon"]``.
    """
    return list_available_metrics()


@make_tool
def get_metric_id_tool(metric_name: str) -> int:  # noqa: D401
    """Look-up the internal *metric_id* for a given metric name.

    Args:
        metric_name (str): The textual metric name, e.g. ``"coupon"``.

    Returns:
        int: The primary-key identifier corresponding to *metric_name*.
    """
    return get_metric_id(metric_name)


@make_tool
def get_metric_value_by_id_tool(metric_id: int, year: int) -> float:
    """Fetch the numeric value for a metric in a specific year.

    Args:
        metric_id (int): Identifier obtained from :func:`get_metric_id_tool`.
        year (int): Calendar year, e.g. ``2015``.

    Returns:
        float: The recorded percentage value for that *(metric_id, year)* pair.
    """
    return get_metric_value_by_id(metric_id, year)


@make_tool
def get_rate_adjustment_tool(year: int, adjustment_type: str) -> float:
    """Retrieve a signed rate-adjustment delta for a given year.

    Args:
        year (int): Calendar year (e.g. ``2015``).
        adjustment_type (str): Adjustment label such as ``"rate_reduction_swaps"``.

    Returns:
        float: Adjustment in percentage points (negative → borrowing rate decreases).
    """
    return get_rate_adjustment(year, adjustment_type)


# --------------------------  Distraction / noise tools  --------------------------
@make_tool
def list_economic_series_for_year_tool(year: int) -> List[str]:
    """List names of *unrelated* economic series for the supplied year.

    Args:
        year (int): Calendar year.

    Returns:
        List[str]: Series names (irrelevant to the main borrowing-rate task).
    """
    return list_economic_series_for_year(year)


@make_tool
def get_economic_figure_tool(year: int, series_name: str) -> Optional[float]:  # type: ignore
    """Return a single figure from the noise table (not needed for the task).

    Args:
        year (int): Calendar year.
        series_name (str): Name from :func:`list_economic_series_for_year_tool`.

    Returns:
        float | None: The stored number, or ``None`` if absent.
    """
    return get_economic_figure(year, series_name)

###############################################################################
#                               BUILD THE AGENT                               #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to every available tool.

    Args:
        model_name (str, optional): Name of the chat model. Defaults to ``"gpt-3.5-turbo-0613"``.
        api_key (str, optional): OpenAI-compatible API key. Defaults to ``None``.
        api_base (str, optional): Alternative base URL for the API. Defaults to ``None``.

    Returns:
        ToolCallingAgent: Ready-to-use agent instance.
    """
    toolset = [
        list_available_metrics_tool,
        get_metric_id_tool,
        get_metric_value_by_id_tool,
        get_rate_adjustment_tool,
        list_economic_series_for_year_tool,
        get_economic_figure_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=llm,
        max_steps=10,           # plenty for a simple 2-hop reasoning chain
        verbosity_level=0,      # override in tests if step-by-step logs needed
        return_full_result=True,
    )

###############################################################################
#                              CLI ENTRY-POINT                                #
###############################################################################

def main() -> None:  # noqa: D401
    """Execute the LLM agent and persist both the answer and the verbose trace."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent via smolagents.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model to use")
    parser.add_argument("--api_key", default=None, help="API key for the provider")
    parser.add_argument("--api_base", default=None, help="Custom base URL if needed")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(agent_result.output.strip(), encoding="utf-8")

    verbose_payload: dict[str, Any] = {
        "answer": agent_result.output,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m)  # type: ignore[attr-defined]
            for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()