import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents import Tool, ToolCallingAgent
from smolagents.tools import tool as _tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions (wrapped around the augmented SQLite DB)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_plan_names as _list_all_plan_names,
    list_all_aliases as _list_all_aliases,
    resolve_alias as _resolve_alias,
    list_available_fiscal_years as _list_available_fiscal_years,
    get_yearly_shares_kt as _get_yearly_shares_kt,
    sum_total_yearly_shares_kt as _sum_total_yearly_shares_kt,
    # optional / distractor helpers
    list_plans_by_category as _list_plans_by_category,
    get_cumulative_shares_kt as _get_cumulative_shares_kt,
)

###############################################################################
#  Wrap each DB helper in a *smolagents* Tool with well-formed docstrings
###############################################################################


@_tool
def list_all_plan_names() -> List[str]:
    """Return every canonical equity-compensation plan name.

    Returns:
        List[str]: Alphabetically sorted canonical names of all plans.
    """
    return _list_all_plan_names()


@_tool
def list_all_aliases() -> List[str]:
    """Return every textual alias that maps to a plan.

    Returns:
        List[str]: All aliases (and in some cases canonical names) that can be
        resolved via *resolve_alias*.
    """
    return _list_all_aliases()


@_tool
def resolve_alias(alias_or_name: str) -> Optional[str]:
    """Convert *alias_or_name* to its canonical plan name.

    Args:
        alias_or_name (str): Either a canonical plan name **or** one of its
            textual aliases (e.g. "Vertex 401 ( k ) Plan").

    Returns:
        Optional[str]: The canonical plan name if resolution succeeds,
        otherwise *None*.
    """
    return _resolve_alias(alias_or_name)


@_tool
def list_available_fiscal_years() -> List[int]:
    """Return all fiscal years for which share data exist.

    Returns:
        List[int]: Fiscal years sorted in ascending order.
    """
    return _list_available_fiscal_years()


@_tool
def get_yearly_shares_kt(plan_name: str, fiscal_year: int) -> int:
    """Return the shares (in **thousands**) reserved for a plan in a year.

    Args:
        plan_name (str): The canonical plan name (or a resolvable alias).
        fiscal_year (int): Fiscal year of interest (e.g. ``2005``).

    Returns:
        int: Share count expressed in thousands of shares.
    """
    return _get_yearly_shares_kt(plan_name, fiscal_year)


@_tool
def sum_total_yearly_shares_kt(fiscal_year: int) -> int:
    """Return aggregate shares across **all** plans for a fiscal year.

    Args:
        fiscal_year (int): Fiscal year for which the total is requested.

    Returns:
        int: Total shares (in thousands) across every plan for *fiscal_year*.
    """
    return _sum_total_yearly_shares_kt(fiscal_year)


# ---------------------------- optional / distractor -------------------------


@_tool
def list_plans_by_category(category_name: str) -> List[str]:
    """Return canonical plan names that belong to *category_name*.

    Args:
        category_name (str): Exact category label (case-sensitive).

    Returns:
        List[str]: Canonical plan names within the specified category.
    """
    return _list_plans_by_category(category_name)


@_tool
def get_cumulative_shares_kt(plan_name: str) -> int:
    """Return the cumulative shares across *all* years for *plan_name*.

    Args:
        plan_name (str): Canonical plan name (or resolvable alias).

    Returns:
        int: Sum of shares (in thousands) for the plan across every fiscal year.
    """
    return _get_cumulative_shares_kt(plan_name)


###############################################################################
#  Helper – construct the ToolCallingAgent wired to our toolset
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a *ToolCallingAgent* instance with all tools.

    Args:
        model_name (str, optional): Chat model identifier recognised by
            ``OpenAIModel``. Defaults to ``gpt-3.5-turbo-0613``.
        api_key (str, optional): API key for the chosen provider.
        api_base (str, optional): Alternate base URL (e.g. Azure).

    Returns:
        ToolCallingAgent: Ready-to-run agent instance.
    """
    tool_objects: List[Tool] = [
        list_all_plan_names,
        list_all_aliases,
        resolve_alias,
        list_available_fiscal_years,
        get_yearly_shares_kt,
        sum_total_yearly_shares_kt,
        # optional helpers (distractors)
        list_plans_by_category,
        get_cumulative_shares_kt,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=10,
        return_full_result=True,
    )
    return agent


###############################################################################
#  CLI entry-point – run the agent and persist outputs
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Execute the financial-analysis LLM agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with agent reasoning & tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (or compatible)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (for Azure etc.)")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt supplied by the harness
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs so the evaluation harness can read them
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
