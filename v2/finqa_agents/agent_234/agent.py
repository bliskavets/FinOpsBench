import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent  # type: ignore
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers (imported from our *augmented* toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_scenarios,
    get_scenario_name_by_year,
    list_assumptions_for_scenario,
    get_impact_on_pension_expense,
    list_all_pronouncements,
    get_employee_salary,
    get_market_close,
)

###############################################################################
# smolagents.Tool wrappers – each with explicit type hints (REQUIRED)
###############################################################################


@_make_tool
def list_available_scenarios_tool() -> List[str]:
    """Return the names of every scenario stored in the database.

    Returns:
        List[str]: Scenario names (e.g., ["Baseline-2008", "Baseline-2009"].)
    """
    return list_available_scenarios()


@_make_tool
def get_scenario_name_by_year_tool(year: int) -> Optional[str]:
    """Given a calendar year, return the corresponding scenario name.

    Args:
        year (int): Calendar year (e.g., 2008).

    Returns:
        Optional[str]: Scenario name or ``None`` if not found.
    """
    return get_scenario_name_by_year(year)


@_make_tool
def list_assumptions_for_scenario_tool(scenario_name: str) -> List[str]:
    """List assumption-change descriptions for the provided scenario.

    Args:
        scenario_name (str): Exact scenario name (e.g., "Baseline-2008").

    Returns:
        List[str]: Descriptions of assumption changes evaluated.
    """
    return list_assumptions_for_scenario(scenario_name)


@_make_tool
def get_impact_on_pension_expense_tool(
    scenario_name: str,
    assumption_description: str,
) -> Optional[float]:
    """Return the estimated pension-expense impact for an assumption.

    Args:
        scenario_name (str): Scenario identifier (e.g., "Baseline-2008").
        assumption_description (str): Exact assumption description.

    Returns:
        Optional[float]: Impact in millions of USD or ``None`` if not found.
    """
    return get_impact_on_pension_expense(scenario_name, assumption_description)


# -------------------------- Supplementary / distraction tools --------------


@_make_tool
def list_all_pronouncements_tool() -> List[Tuple[str, str, int]]:
    """Return accounting pronouncements stored for reference (decoy).

    Returns:
        List[Tuple[str, str, int]]: (code, description, issue_year) tuples.
    """
    return list_all_pronouncements()


@_make_tool
def get_employee_salary_tool(name: str) -> Optional[float]:
    """Return salary for the given employee (irrelevant to pension task).

    Args:
        name (str): Employee first name (case-sensitive).

    Returns:
        Optional[float]: Salary in USD or ``None`` if employee not found.
    """
    return get_employee_salary(name)


@_make_tool
def get_market_close_tool(index_name: str, date: str) -> Optional[float]:
    """Return market index closing value (irrelevant – distraction).

    Args:
        index_name (str): Name of the equity index (e.g., "S&P 500").
        date (str): ISO date "YYYY-MM-DD".

    Returns:
        Optional[float]: Closing value or ``None`` if not found.
    """
    return get_market_close(index_name, date)

###############################################################################
# Build ToolCallingAgent
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to our domain tools."""

    tool_objects = [
        list_available_scenarios_tool,
        get_scenario_name_by_year_tool,
        list_assumptions_for_scenario_tool,
        get_impact_on_pension_expense_tool,
        # extras (noise)
        list_all_pronouncements_tool,
        get_employee_salary_tool,
        get_market_close_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )
    return agent

###############################################################################
# Main – CLI interface expected by the evaluation harness
###############################################################################

def main() -> None:
    """Run the agent with a supplied system prompt and persist the outputs."""

    parser = argparse.ArgumentParser(description="Run the pension-expense QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use")
    parser.add_argument("--api_key", default=None, help="Model provider API key")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    parser.add_argument("--output", required=True, help="Path to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="Path to write verbose JSON with reasoning + tool calls",
    )
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist the outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
