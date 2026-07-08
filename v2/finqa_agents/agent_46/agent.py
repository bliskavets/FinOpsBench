import argparse
import json
from pathlib import Path
from typing import List, Optional, Dict, Any

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for running this script.\n"
        "Install it with:    pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific Python functions implemented earlier (tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_compensation_plans as _list_available_compensation_plans,
    get_internal_plan_identifier as _get_internal_plan_identifier,
    get_fiscal_year_identifier as _get_fiscal_year_identifier,
    get_fiscal_quarter_identifier as _get_fiscal_quarter_identifier,
    fetch_units_granted as _fetch_units_granted,
    compute_integer_average as _compute_integer_average,
    get_all_years_with_quarterly_grants as _get_all_years_with_quarterly_grants,
    # Distractors
    get_shares_repurchased as _get_shares_repurchased,
    get_employee_purchase_volume as _get_employee_purchase_volume,
)

###############################################################################
#                              Tool wrappers                                  #
###############################################################################


@_make_tool
def list_available_compensation_plans() -> List[str]:
    """Return all compensation-plan names.

    Returns:
        List[str]: List containing the human-readable names of every
            compensation plan stored in the internal database.
    """
    return _list_available_compensation_plans()


@_make_tool
def get_internal_plan_identifier(plan_name: str) -> int:
    """Translate *plan_name* to the internal numeric id.

    Args:
        plan_name (str): Exact, human-readable name of the plan (e.g.
            "Long-Term Incentive Plan").

    Returns:
        int: Internal ``plan_id`` uniquely identifying the plan in the DB.
    """
    return _get_internal_plan_identifier(plan_name)


@_make_tool
def get_fiscal_year_identifier(year_number: int) -> int:
    """Convert a calendar year to its internal identifier.

    Args:
        year_number (int): Four-digit calendar year (e.g. ``2012``).

    Returns:
        int: Internal ``year_id`` associated with *year_number*.
    """
    return _get_fiscal_year_identifier(year_number)


@_make_tool
def get_fiscal_quarter_identifier(quarter_num: int) -> int:
    """Convert fiscal quarter number to the internal id.

    Args:
        quarter_num (int): Fiscal quarter between 1 and 4 (inclusive).

    Returns:
        int: Internal ``quarter_id`` for the requested fiscal quarter.
    """
    return _get_fiscal_quarter_identifier(quarter_num)


@_make_tool
def fetch_units_granted(plan_id: int, year_id: int, quarter_id: int) -> int:
    """Return the number of units granted for a plan/year/quarter.

    Args:
        plan_id (int): Internal identifier of the compensation plan.
        year_id (int): Internal identifier of the fiscal year.
        quarter_id (int): Internal identifier of the fiscal quarter.

    Returns:
        int: Number of performance-based restricted stock units granted.
    """
    return _fetch_units_granted(plan_id, year_id, quarter_id)


@_make_tool
def compute_integer_average(values: List[int]) -> int:
    """Compute the rounded arithmetic mean of *values*.

    Args:
        values (List[int]): List of integers to average.

    Returns:
        int: Average of *values*, rounded using Python standard rules.
    """
    return _compute_integer_average(values)


# ---------------------------------------------------------------------------
#  Extra / distraction tools – not required for the optimal solution
# ---------------------------------------------------------------------------


@_make_tool
def get_all_years_with_quarterly_grants(plan_id: int, quarter_num: int) -> List[int]:
    """List years that contain at least one grant record.

    Args:
        plan_id (int): Internal identifier of the compensation plan.
        quarter_num (int): Fiscal quarter (1–4) to search.

    Returns:
        List[int]: Sorted list of calendar years having at least one matching
            grant record.
    """
    return _get_all_years_with_quarterly_grants(plan_id, quarter_num)


@_make_tool
def get_shares_repurchased(year_number: int) -> int:
    """Return shares repurchased in *year_number* (distractor).

    Args:
        year_number (int): Calendar year.

    Returns:
        int: Total shares repurchased during *year_number*.
    """
    return _get_shares_repurchased(year_number)


@_make_tool
def get_employee_purchase_volume(employee_id: int, year_number: int) -> int:
    """Return ESPP shares bought by an employee (distractor).

    Args:
        employee_id (int): Synthetic employee identifier.
        year_number (int): Calendar year of interest.

    Returns:
        int: Shares purchased via ESPP in the specified year.
    """
    return _get_employee_purchase_volume(employee_id, year_number)


###############################################################################
#                           Agent construction                                #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* wired to every available tool.

    Args:
        model_name (str, optional): Chat-model name understood by the
            evaluation environment. Defaults to ``"gpt-3.5-turbo-0613"``.
        api_key (str, optional): API key for the model provider.
        api_base (str, optional): Alternative base URL for the provider.

    Returns:
        ToolCallingAgent: Configured agent instance ready to run on a prompt.
    """

    tool_objects = [
        list_available_compensation_plans,
        get_internal_plan_identifier,
        get_fiscal_year_identifier,
        get_fiscal_quarter_identifier,
        fetch_units_granted,
        compute_integer_average,
        # Extras
        get_all_years_with_quarterly_grants,
        get_shares_repurchased,
        get_employee_purchase_volume,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # Verbose enough for debugging
        return_full_result=True,
    )
    return agent


###############################################################################
#                              CLI wrapper                                    #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent with the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to write the agent's full reasoning / tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)  # returns a ToolExecutionResult

    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload: Dict[str, Any] = {
        "final_answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
