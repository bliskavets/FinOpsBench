import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents (light-weight LLM + tools framework)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – installed in evaluation env
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`.\n"
        f"Original error: {exc}"
    )

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_award_ids_for_year,
    get_grant_date_fair_values,
    compute_arithmetic_mean,
    calculate_percentage_change,
    get_market_volatility,
    list_employee_purchase_years,
)

###############################################################################
#                               TOOL WRAPPERS                                 #
###############################################################################

@make_tool
def list_award_ids_for_year_tool(year: int) -> List[int]:
    """Return the identifiers of all share-awards granted in a given year.

    Args:
        year: Calendar year (e.g., 2006).

    Returns:
        A list of *award_id* integers corresponding to awards granted in *year*.
    """
    return list_award_ids_for_year(year)


@make_tool
def get_grant_date_fair_values_tool(award_id: int) -> List[float]:
    """Retrieve the grant-date fair-value(s) in USD for a specific award.

    Args:
        award_id: Unique identifier of the share-award.

    Returns:
        A list of fair-value numbers (floats, USD).
    """
    return get_grant_date_fair_values(award_id)


@make_tool
def compute_arithmetic_mean_tool(numbers: List[float]) -> float:
    """Compute the arithmetic mean of a list of numbers.

    Args:
        numbers: List of floats.

    Returns:
        Arithmetic mean of *numbers*.
    """
    return compute_arithmetic_mean(numbers)


@make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Calculate percentage change from *old_value* to *new_value*.

    Args:
        old_value: Baseline value.
        new_value: Comparison value.

    Returns:
        Percentage change computed as (new − old) / old × 100.
    """
    return calculate_percentage_change(old_value, new_value)


# ------------------------ Distraction / supplementary tools -----------------
@make_tool
def get_market_volatility_tool(year: int) -> float:
    """Return synthetic market volatility percentage for the given year.

    Args:
        year: Calendar year.

    Returns:
        Volatility percentage (float).  Not required for the main task.
    """
    return get_market_volatility(year)


@make_tool
def list_employee_purchase_years_tool(employee_id: int) -> List[int]:
    """List the years in which an employee participated in the ESPP.

    Args:
        employee_id: Unique identifier of the employee.

    Returns:
        List of calendar years (ints).  Irrelevant to the target calculation.
    """
    return list_employee_purchase_years(employee_id)

###############################################################################
#                               AGENT BUILDER                                 #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Assemble a ToolCallingAgent wired to our domain tools.

    Args:
        model_name: OpenAI chat-model identifier.
        api_key:    OpenAI API key.
        api_base:   Optional custom base URL.

    Returns:
        Configured ToolCallingAgent instance.
    """
    tool_objects = [
        list_award_ids_for_year_tool,
        get_grant_date_fair_values_tool,
        compute_arithmetic_mean_tool,
        calculate_percentage_change_tool,
        get_market_volatility_tool,          # decoy
        list_employee_purchase_years_tool,   # decoy
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
#                                   CLI                                       #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the LLM agent on the synthetic finance task.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt TXT file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store verbose agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    final_answer: str = str(agent_result.output).strip()
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
