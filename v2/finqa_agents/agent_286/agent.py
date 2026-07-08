import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Third-party – smolagents                                                   
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluator supplies package
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions imported from our augmented toolkit              
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_division_id_by_name,
    get_expense_components,
    get_specific_expense,
    list_sensitivity_scenarios,
    get_sensitivity_impact,
    get_one_cent_price_increase_impact,
    get_total_expense_across_divisions,
    calculate_percentage,
)

###############################################################################
# Wrap every domain function with the smolagents @tool decorator.             #
# smolagents requires **explicit** return-type annotations.                   #
###############################################################################

@_make_tool
def get_division_id_by_name_tool(name: str) -> int:
    """Return the internal identifier associated with a business division.

    Args:
        name: Division name such as ``"mainline"`` or ``"regional"``.

    Returns:
        The numeric ``division_id`` that uniquely identifies the division.
    """
    return get_division_id_by_name(name)


@_make_tool
def get_expense_components_tool(division_id: int, fiscal_year: int) -> List[Tuple[str, float]]:
    """List **all** expense components and their amounts for a division/year.

    Args:
        division_id: The numeric identifier of the business division.
        fiscal_year: The calendar year whose expenses should be returned.

    Returns:
        A list of ``(component_name, amount_musd)`` tuples where
        ``amount_musd`` is expressed in **millions** of U.S. dollars.
    """
    return get_expense_components(division_id, fiscal_year)


@_make_tool
def get_specific_expense_tool(division_id: int, fiscal_year: int, component: str) -> float:
    """Return the amount for *one* expense component.

    Args:
        division_id: Numeric id of the division.
        fiscal_year: Calendar year of interest.
        component: Expense component label (e.g. ``"fuel"``).

    Returns:
        The amount in millions of U.S. dollars that the specified component
        contributes to the division’s expenses for the given year.
    """
    return get_specific_expense(division_id, fiscal_year, component)


@_make_tool
def list_sensitivity_scenarios_tool(fiscal_year: int, name_filter: Optional[str] = None) -> List[Tuple[int, str]]:
    """List sensitivity scenarios that exist for *fiscal_year*.

    Args:
        fiscal_year: Year for which scenarios are requested.
        name_filter: Optional case-insensitive substring that the scenario’s
            name must contain in order to be included.

    Returns:
        A list of ``(scenario_id, scenario_name)`` tuples.
    """
    return list_sensitivity_scenarios(fiscal_year, name_filter)


@_make_tool
def get_sensitivity_impact_tool(scenario_id: int, unit: str) -> float:
    """Return the monetary impact for a scenario & reporting *unit*.

    Args:
        scenario_id: Identifier obtained from ``list_sensitivity_scenarios``.
        unit: Unit string exactly as stored in the DB, e.g. ``"1 cent/gal"``.

    Returns:
        The impact in millions of U.S. dollars.
    """
    return get_sensitivity_impact(scenario_id, unit)


@_make_tool
def get_one_cent_price_increase_impact_tool(fiscal_year: int) -> float:
    """Convenience helper that directly returns the +1-cent/gal impact.

    Args:
        fiscal_year: Year for which the jet-fuel price sensitivity is needed.

    Returns:
        Incremental aircraft-fuel cost (millions USD) associated with a
        one-cent-per-gallon fuel-price increase.
    """
    return get_one_cent_price_increase_impact(fiscal_year)


@_make_tool
def get_total_expense_across_divisions_tool(year: int, component: str) -> float:
    """Aggregate an expense component across **all** divisions (distractor).

    Args:
        year: Calendar year of interest.
        component: Expense component label (e.g. ``"fuel"``).

    Returns:
        Sum of the specified expense component across all divisions, expressed
        in millions of U.S. dollars.
    """
    return get_total_expense_across_divisions(year, component)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, precision: int = 2) -> float:
    """Compute ``part / whole × 100``.

    Args:
        part: Numerator value.
        whole: Denominator value.
        precision: Number of decimals to round the result to (default = 2).

    Returns:
        The calculated percentage, rounded to *precision* decimal places.
    """
    return calculate_percentage(part, whole, precision)

###############################################################################
# Build the agent                                                            
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to our tool wrappers."""

    tool_objects = [
        get_division_id_by_name_tool,
        get_expense_components_tool,
        get_specific_expense_tool,
        list_sensitivity_scenarios_tool,
        get_sensitivity_impact_tool,
        get_one_cent_price_increase_impact_tool,
        get_total_expense_across_divisions_tool,
        calculate_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI entry-point                                                            
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the supplied system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Execute the finance-QA agent with tools.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File that will receive the agent’s final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the full agent run (messages + tool calls)")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Read the system prompt
    # ---------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ---------------------------------------------------------------------
    # 2️⃣  Build and invoke the tool-calling agent
    # ---------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # ---------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": run_result.output,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in run_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()