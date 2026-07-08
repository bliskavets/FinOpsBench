import argparse
import json
from pathlib import Path
from typing import List, Optional, Any

from smolagents import Tool, ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as _tool

# ---------------------------------------------------------------------------
# Business-domain functions (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
import tools_augmented as _biz

###############################################################################
# Helper – very small adapter around smolagents.tools.tool so that *all*       #
# docstrings follow **Google-style** format that the library can parse.        #
###############################################################################

@_tool
def list_fiscal_years_tool() -> List[int]:
    """Return every fiscal year stored in the finance system.

    Returns:
        List[int]: Fiscal years in ascending order.
    """
    return _biz.list_fiscal_years()


@_tool
def list_divisions_tool(active_only: bool = True) -> List[str]:
    """Return the names of business divisions.

    Args:
        active_only (bool, optional): If *True* (default) only divisions whose
            status is ``"active"`` are returned.  If *False* inactive
            divisions are included as well.

    Returns:
        List[str]: The requested division names.
    """
    return _biz.list_divisions(active_only=active_only)


@_tool
def get_division_status_tool(division_name: str) -> str:
    """Return the *status* of a division (e.g. ``"active"``).

    Args:
        division_name (str): Exact name of the division.

    Returns:
        str: Status label of the division.
    """
    return _biz.get_division_status(division_name)


@_tool
def get_cash_flow_tool(year: int, division_name: str) -> float:
    """Return the cash-flow amount for a single division in a given year.

    Args:
        year (int): Fiscal year (e.g. 2012).
        division_name (str): Name of the division.

    Returns:
        float: Cash-flow expressed in **millions** of USD.
    """
    return _biz.get_cash_flow(year, division_name)


@_tool
def aggregate_cash_flow_tool(year: int, include_inactive: bool = False) -> float:
    """Return *total* cash-flow across divisions for a fiscal year.

    Args:
        year (int): Fiscal year of interest.
        include_inactive (bool, optional): If *True* inactive divisions are
            included in the total; default is *False*.

    Returns:
        float: Consolidated cash-flow (millions USD).
    """
    return _biz.aggregate_cash_flow(year, include_inactive=include_inactive)


@_tool
def compute_average_tool(values: List[float]) -> float:
    """Return the arithmetic mean of *values*.

    Args:
        values (List[float]): A non-empty list of numeric values.

    Returns:
        float: The average of the supplied numbers.
    """
    return _biz.compute_average(values)

# ---------------------------------------------------------------------------
# Distractor tools – present but **not** required for the optimal plan.
# ---------------------------------------------------------------------------

@_tool
def list_metrics_tool() -> List[str]:
    """Return available corporate-level metric names (distractor).

    Returns:
        List[str]: Metric names such as ``"net_sales"``.
    """
    return _biz.list_metrics()


@_tool
def get_metric_value_tool(year: int, metric_name: str) -> float:
    """Return the value of a metric for a given year (distractor).

    Args:
        year (int): Fiscal year.
        metric_name (str): Name of the metric, exactly as given by
            :func:`list_metrics_tool`.

    Returns:
        float: Metric amount (millions USD).
    """
    return _biz.get_metric_value(year, metric_name)

# ---------------------------------------------------------------------------
# Build the ToolCallingAgent
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a *smolagents* ToolCallingAgent wired to the tool wrappers."""

    tools: List[Tool] = [
        list_fiscal_years_tool,
        list_divisions_tool,
        get_division_status_tool,
        get_cash_flow_tool,
        aggregate_cash_flow_tool,
        compute_average_tool,
        list_metrics_tool,      # distractor
        get_metric_value_tool,  # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the LLM agent and persist its answer plus verbose trace."""

    parser = argparse.ArgumentParser(description="Run the finance-question agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's full reasoning")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = _build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result: Any = agent.run(system_prompt)

    # 3️⃣  Extract final answer & verbose payload
    final_answer = str(getattr(result, "output", result)).strip()
    verbose_payload = {
        "output": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in getattr(result, "messages", [])
        ],
    }

    # 4️⃣  Persist
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
