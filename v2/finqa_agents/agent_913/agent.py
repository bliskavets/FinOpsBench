import argparse
import json
from pathlib import Path
from typing import List, Optional, Dict

# ----------------------------------------------------------------------------
# External dependency – smolagents
# ----------------------------------------------------------------------------
try:
    from smolagents.tools import tool  # decorator turning a callable into a Tool object
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – the eval environment provides the package
    raise ImportError(
        "The 'smolagents' package is required but not installed.\n"
        "Install it with:  pip install smolagents"
    ) from exc

# ----------------------------------------------------------------------------
# Domain-specific primitives imported from tools_augmented.py
# ----------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    list_company_credit_facilities,
    facilities_maturing_in,
    get_facility_overview,
    get_loc_percentage,
    get_total_drawn_amount,
    compute_loc_sub_limit_million,
)

# ----------------------------------------------------------------------------
# Tool wrappers – each exported as a smolagents.Tool via the @tool decorator
# ----------------------------------------------------------------------------

@tool
def list_companies_tool() -> List[str]:
    """Return the names of **all** companies recorded in the finance database.

    Returns:
        A list of company names as strings.
    """
    return list_companies()


@tool
def list_company_credit_facilities_tool(company_name: str, active_only: bool = True) -> List[str]:
    """Return facility codes that belong to the specified company.

    Args:
        company_name: Exact company name as returned by ``list_companies()``.
        active_only : When *True* (default) include only facilities whose ``is_active`` flag is 1.

    Returns:
        A list of facility **codes** (strings).
    """
    return list_company_credit_facilities(company_name, active_only=active_only)


@tool
def facilities_maturing_in_tool(company_name: str, year: int) -> List[str]:
    """Return facility codes whose *maturity date* falls in the supplied calendar year.

    Args:
        company_name: Exact company name for which to perform the lookup.
        year        : Four-digit calendar year (e.g. ``2021``).

    Returns:
        A list of facility codes (strings) maturing in the given year.
    """
    return facilities_maturing_in(company_name, year)


@tool
def get_facility_overview_tool(facility_code: str) -> Dict[str, str | int]:
    """Return key descriptive attributes for a credit facility.

    Args:
        facility_code: Unique short identifier of the facility (e.g. ``"CF2021AUG"``).

    Returns:
        A dictionary containing ``description, currency, commitment_million, start_date,``
        ``maturity_date,`` and ``is_active``.
    """
    return get_facility_overview(facility_code)


@tool
def get_loc_percentage_tool(facility_code: str, as_of_date: Optional[str] = None) -> int:
    """Return the LOC percentage sub-limit for a facility.

    Args:
        facility_code: Unique code of the credit facility.
        as_of_date   : Optional ``YYYY-MM-DD`` string. When supplied, the rule that was in force
                        *on or before* this date is returned.  If omitted, the latest rule is used.

    Returns:
        Integer percentage (0–100).
    """
    return get_loc_percentage(facility_code, as_of_date=as_of_date)


@tool
def get_total_drawn_amount_tool(facility_code: str) -> int:
    """Return the aggregate amount (in millions of USD) already drawn under a facility.

    Args:
        facility_code: Unique code of the credit facility.

    Returns:
        Integer amount (millions of USD) representing total draws – **not** needed for the
        target question but available as a distraction.
    """
    return get_total_drawn_amount(facility_code)


@tool
def compute_loc_sub_limit_million_tool(facility_code: str) -> int:
    """One-shot helper that multiplies commitment by LOC percentage.

    Args:
        facility_code: Unique code of the credit facility.

    Returns:
        The LOC sub-limit in *millions* of USD.
    """
    return compute_loc_sub_limit_million(facility_code)


# ----------------------------------------------------------------------------
# Helper to wire up the ToolCallingAgent
# ----------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:  # noqa: D401
    """Instantiate and configure a ``ToolCallingAgent`` with the domain tools.

    Args:
        model_name:   Chat-model name (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key:      OpenAI API key or compatible provider key.
        api_base:     Optional alternative base URL for the API.

    Returns:
        A fully-configured ``ToolCallingAgent`` ready to `run()`.
    """

    tool_objects = [
        list_companies_tool,
        list_company_credit_facilities_tool,
        facilities_maturing_in_tool,
        get_facility_overview_tool,
        get_loc_percentage_tool,
        get_total_drawn_amount_tool,  # noise but intentionally exposed
        compute_loc_sub_limit_million_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,          # generous budget
        verbosity_level=20,    # include tool traces in verbose output
        return_full_result=True,
    )
    return agent


# ----------------------------------------------------------------------------
# CLI entry-point – conforms to the contract laid out in the specification
# ----------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – imperative entry-point
    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument("--output", required=True, help="File where the agent's *final answer* will be stored")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the reasoning/tool trace")
    args = parser.parse_args()

    # 1️⃣  System prompt assembled offline during dataset generation
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Fire up the agent and let it reason
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  smolagents may return either a plain string or an object with `.output`
    if isinstance(result, str):
        final_answer: str = result.strip()
        messages = []
    else:
        final_answer = str(result.output).strip()
        messages = result.messages  # type: ignore[attr-defined]

    # 4️⃣  Persist outputs for evaluation / debugging
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps({"messages": messages}, default=str))


if __name__ == "__main__":
    main()