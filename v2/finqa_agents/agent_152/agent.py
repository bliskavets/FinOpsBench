import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents (light-weight tool-calling agent framework)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business-logic functions (defined in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_plan_id_by_code,
    list_all_plan_codes,
    list_available_metrics,
    get_metric_amount,
    get_average_assets,
    get_total_contributions,
)

###############################################################################
# 1️⃣  Wrap each domain function in a smolagents Tool with a proper docstring
###############################################################################


@_make_tool
def get_plan_id_by_code_tool(plan_code: str) -> int:  # noqa: D401
    """Return the internal numeric identifier for a retirement plan.

    Args:
        plan_code (str): Public short code of the plan (e.g., "MRRP", "SSP").

    Returns:
        int: Internal *plan_id* corresponding to ``plan_code``.
    """
    return get_plan_id_by_code(plan_code)


@_make_tool
def list_all_plan_codes_tool() -> List[str]:  # noqa: D401
    """List every plan code that exists in the database.

    Returns:
        List[str]: Sorted list of all plan codes (e.g., ["DCP", "MRRP", ...]).
    """
    return list_all_plan_codes()


@_make_tool
def list_available_metrics_tool(plan_id: int, year: int) -> List[str]:  # noqa: D401
    """Enumerate metric names stored for a given plan and year.

    Args:
        plan_id (int): Internal identifier of the plan obtained via
            ``get_plan_id_by_code_tool``.
        year (int): Calendar year of interest (e.g., 2012).

    Returns:
        List[str]: List of metric strings such as ``["assets", "obligation"]``.
    """
    return list_available_metrics(plan_id, year)


@_make_tool
def get_metric_amount_tool(plan_id: int, year: int, metric: str) -> float:  # noqa: D401
    """Return the numeric amount for a specific metric.

    Args:
        plan_id (int): Internal plan identifier.
        year (int): Calendar year (e.g., 2012).
        metric (str): Name of the metric, for example ``"assets"`` or
            ``"obligation"``.  The lookup is case-insensitive.

    Returns:
        float: Amount in *millions* of USD for the requested metric.
    """
    return get_metric_amount(plan_id, year, metric)


@_make_tool
def get_average_assets_tool(plan_id: int, start_year: int, end_year: int) -> float:  # noqa: D401
    """Return the average yearly *assets* between two years (inclusive).

    Args:
        plan_id (int): Internal plan identifier.
        start_year (int): First year of the range (inclusive).
        end_year (int): Last year of the range (inclusive).

    Returns:
        float: Average assets (millions of USD) over the given period.
    """
    return get_average_assets(plan_id, start_year, end_year)


@_make_tool
def get_total_contributions_tool(plan_id: int, start_year: int, end_year: int) -> float:  # noqa: D401
    """Return the total *contributions* metric over a period.

    Args:
        plan_id (int): Internal plan identifier.
        start_year (int): First year of the range (inclusive).
        end_year (int): Last year of the range (inclusive).

    Returns:
        float: Sum of contributions (millions of USD) for the period.
    """
    return get_total_contributions(plan_id, start_year, end_year)

###############################################################################
# 2️⃣  Helper to build a ToolCallingAgent wired to the above tool wrappers
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent pre-loaded with our financial tools.

    Args:
        model_name (str): Chat-model identifier understood by *OpenAIModel*.
        api_key (Optional[str]): OpenAI API key.
        api_base (Optional[str]): Alternative API base URL (if any).

    Returns:
        ToolCallingAgent: Configured agent instance ready to run.
    """

    tools: List[Tool] = [
        get_plan_id_by_code_tool,
        list_all_plan_codes_tool,
        list_available_metrics_tool,
        get_metric_amount_tool,
        get_average_assets_tool,
        get_total_contributions_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent

###############################################################################
# 3️⃣  CLI entry-point – execute agent, save answer & verbose trace
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the given system prompt and persist its outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store agent's reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Alternative OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    # smolagents returns an object whose `.output` holds the final answer
    final_answer: str = str(agent_result.output).strip()

    # 3️⃣  Persist results
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "final_answer": final_answer,
        "messages": agent_result.messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, default=str))


if __name__ == "__main__":
    main()
