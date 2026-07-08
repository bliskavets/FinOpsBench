import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents (provides the Tool / Agent infrastructure)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – expected in eval env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with:  pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers – imported from the augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    fetch_project_id,
    list_cost_records,
    compute_percentage_change,
    list_all_projects,
    list_all_departments,
    get_marketing_cost,
)

###############################################################################
# 1️⃣  Tool wrappers – expose Python helpers through JSON-schema compliant
#     interfaces so that OpenAI function-calling can work.  **Every wrapper
#     MUST have a docstring with an Args / Returns section – otherwise
#     smolagents will refuse to build a JSON schema.**
###############################################################################

@make_tool
def fetch_project_id_tool(project_name: str) -> int:
    """Return the internal numeric identifier for a project.

    Args:
        project_name: Human-readable project name (case-insensitive).

    Returns:
        The integer project identifier used inside the database.
    """
    return fetch_project_id(project_name)


@make_tool
def list_cost_records_tool(
    project_id: int,
    *,
    year: int,
    cost_type: str = "R&D",
) -> List[List[float]]:
    """Retrieve departmental cost records for a single project / year.

    Args:
        project_id: Internal numeric ID for the project (use
            ``fetch_project_id_tool`` to obtain it).
        year: Fiscal year of interest, e.g. ``2009``.
        cost_type: Cost category to retrieve – defaults to ``"R&D"``.

    Returns:
        A list of two-element arrays ``[amount_mln, 0.0]`` where the first
        element is the monetary amount in *millions* of USD.  The dummy second
        element exists purely to satisfy JSON schema constraints and can be
        ignored.
    """
    raw = list_cost_records(project_id, year=year, cost_type=cost_type)
    return [[amount, 0.0] for _dept, amount in raw]


@make_tool
def sum_costs_tool(cost_records: List[List[float]]) -> float:
    """Aggregate the numeric amounts contained in *cost_records*.

    Args:
        cost_records: Output from ``list_cost_records_tool`` – each inner list
            must hold the amount (as its first element).

    Returns:
        Total cost expressed in millions of USD.
    """
    total = 0.0
    for entry in cost_records:
        if isinstance(entry, (list, tuple)) and entry:
            try:
                total += float(entry[0])
            except (TypeError, ValueError):
                continue
    return round(total, 6)


@make_tool
def compute_percentage_change_tool(previous_value: float, current_value: float) -> str:
    """Compute the percentage change between two numeric values.

    Args:
        previous_value: Baseline numeric value.
        current_value: New numeric value.

    Returns:
        Percentage change rounded to the nearest integer with a trailing ``%``
        sign – for example ``"73%"``.
    """
    return compute_percentage_change(previous_value, current_value)


@make_tool
def list_all_projects_tool() -> List[str]:
    """List every project name contained in the database.

    Returns:
        Alphabetically-sorted list of project names.
    """
    return list_all_projects()


@make_tool
def list_all_departments_tool() -> List[str]:
    """Return the names of all departments.

    Returns:
        Sorted list of department names stored in the database.
    """
    return list_all_departments()


@make_tool
def get_marketing_cost_tool(project_name: str, year: int) -> float:
    """Obtain Marketing spend for a project in a specific year.

    Args:
        project_name: Human-readable project name.
        year: Fiscal year (e.g. ``2008``).

    Returns:
        Total Marketing cost for the project in *millions* of USD.
    """
    return get_marketing_cost(project_name, year)

###############################################################################
# 2️⃣  Build the ToolCallingAgent                                            #
###############################################################################

def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent.

    Args:
        model_name: Identifier for the LLM chat model (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key: API key for the model provider (if needed).
        api_base: Alternative base URL for the API (useful for proxies).

    Returns:
        A configured ``ToolCallingAgent`` capable of making tool calls.
    """

    tools: List[Tool] = [
        fetch_project_id_tool,
        list_cost_records_tool,
        sum_costs_tool,
        compute_percentage_change_tool,
        list_all_projects_tool,
        list_all_departments_tool,
        get_marketing_cost_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# 3️⃣  CLI entry-point                                                       #
###############################################################################

def main() -> None:
    """Run the LLM agent and persist its answer & reasoning trace."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Path to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="Path to write the agent's verbose trace (JSON)")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name for OpenAI API")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (for compatible proxies)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and execute agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    trace_payload = {
        "final_answer": final_answer,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(trace_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
