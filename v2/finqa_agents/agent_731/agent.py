import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency – provided by the evaluation environment
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise SystemExit(
        "The 'smolagents' package is required for agent execution. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_names,
    get_company_id_by_name,
    list_company_plans,
    get_plan_id,
    get_contribution_amount_thousand,
    list_yearly_contributions_for_plan,
    get_multi_employer_total_for_company_year,
    list_available_years_for_company,
)

###############################################################################
# Tool wrappers – *only* a thin docstring / signature layer is added so that
# they are compliant with smolagents' JSON-schema extraction requirements.
###############################################################################

@_tool
def get_company_names_tool() -> List[str]:
    """Return the names of all companies stored in the database.

    Returns:
        List[str]: A list of company names sorted alphabetically.
    """
    return get_company_names()


@_tool
def get_company_id_by_name_tool(company_name: str) -> int:
    """Translate a human-readable company *name* into its internal identifier.

    Args:
        company_name (str): The full, case-sensitive name of the company
            (e.g. "SL Green Realty Corp").

    Returns:
        int: The internal *company_id* or **0** if the company is not found.
    """
    return get_company_id_by_name(company_name)


@_tool
def list_company_plans_tool(company_id: int, category_filter: Optional[str] = None) -> List[Dict[str, Any]]:
    """List benefit plans that belong to a company.

    Args:
        company_id (int): The internal identifier obtained via
            ``get_company_id_by_name_tool``.
        category_filter (Optional[str]): If provided, only plans whose
            *category* matches this value (e.g. "multi_employer") are
            returned.

    Returns:
        List[Dict[str, Any]]: Each dictionary contains the keys
            ``plan_id``, ``short_name`` and ``category``.
    """
    return list_company_plans(company_id, category_filter)


@_tool
def get_plan_id_tool(company_id: int, plan_short_name: str) -> int:
    """Retrieve the internal *plan_id* for a given plan name.

    Args:
        company_id (int): The identifier of the company that sponsors the plan.
        plan_short_name (str): Human-readable short name, e.g. "Pension Plan".

    Returns:
        int: The unique *plan_id* or **0** if the plan is not found.
    """
    return get_plan_id(company_id, plan_short_name)


@_tool
def get_contribution_amount_thousand_tool(plan_id: int, year: int) -> int:
    """Fetch the contribution amount for a specific *plan* and *year*.

    Args:
        plan_id (int): Internal identifier of the benefit plan.
        year (int): Calendar year (e.g. 2017).

    Returns:
        int: Contribution amount expressed in **thousands** of US dollars; 0 if
        the record does not exist.
    """
    return get_contribution_amount_thousand(plan_id, year)


@_tool
def list_yearly_contributions_for_plan_tool(plan_id: int) -> Dict[int, int]:
    """Return contribution history for a benefit plan.

    Args:
        plan_id (int): Internal identifier of the plan.

    Returns:
        Dict[int, int]: Mapping ``{year: amount_thousand}`` covering all years
        for which data exist.
    """
    return list_yearly_contributions_for_plan(plan_id)


@_tool
def get_multi_employer_total_for_company_year_tool(company_id: int, year: int) -> int:
    """Fetch the *aggregate* multi-employer contributions for a company & year.

    Args:
        company_id (int): Internal company identifier.
        year (int): Calendar year (e.g. 2017).

    Returns:
        int: Total contributions across all multi-employer plans, expressed in
        **thousands** of US dollars; 0 if unavailable.
    """
    return get_multi_employer_total_for_company_year(company_id, year)


@_tool
def list_available_years_for_company_tool(company_id: int) -> List[int]:
    """List the years for which *any* contribution data exist for a company.

    Args:
        company_id (int): Internal identifier of the company.

    Returns:
        List[int]: A sorted list of distinct calendar years.
    """
    return list_available_years_for_company(company_id)


# ---------------------------------------------------------------------------
# Agent factory – returns a ready-to-run ToolCallingAgent instance
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Construct the **smolagents** ToolCallingAgent wired to our finance tools.

    Args:
        model_name (str): Chat-model identifier (e.g. "gpt-3.5-turbo-0613").
        api_key (Optional[str]): API key if required by the provider.
        api_base (Optional[str]): Alternative API URL (optional).

    Returns:
        ToolCallingAgent: Configured agent ready for execution.
    """
    toolset = [
        get_company_names_tool,
        get_company_id_by_name_tool,
        list_company_plans_tool,
        get_plan_id_tool,
        get_contribution_amount_thousand_tool,
        list_yearly_contributions_for_plan_tool,
        get_multi_employer_total_for_company_year_tool,
        list_available_years_for_company_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=12,
        verbosity_level=2,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI wrapper
    """Run the LLM agent with the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent (benefit-plan scenario)")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Path to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="API key (if required)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # Handle both modern and legacy return formats
    if isinstance(result, str):
        final_answer = result.strip()
        verbose_payload: Any = {"output": final_answer}
    else:
        final_answer = result.output.strip()
        verbose_payload = {
            "output": final_answer,
            "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
        }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
