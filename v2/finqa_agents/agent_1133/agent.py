import argparse
import json
from pathlib import Path
from typing import Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as _tool

# ---------------------------------------------------------------------------
#  Import domain-specific helper functions from the *augmented* toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    list_periods_for_company,
    list_asset_categories,
    get_investment_amount,
    compute_total_investments,
    list_audit_adjustments,
    format_percentage,
)

# =============================================================================
#  TOOL WRAPPERS  –  every function exposed to the LLM **must** feature a
#  docstring that documents *all* parameters; otherwise *smolagents* cannot
#  auto-generate a JSON schema and an exception is raised.  This file fixes the
#  missing-docstring issues reported in the previous run.
# =============================================================================


@_tool
def list_companies_tool() -> list:
    """Return an alphabetically-sorted list with the names of all companies
    stored in the finance database.

    Returns:
        A list of company names (``list[str]``).
    """

    return list_companies()


@_tool
def list_periods_for_company_tool(company_name: str) -> list:
    """Return every reporting / transaction *period* that exists in the
    database for the provided company.

    Args:
        company_name: Exact name of the company (case-insensitive).

    Returns:
        A list of period labels (``list[str]``) sorted alphabetically.
    """

    return list_periods_for_company(company_name)


@_tool
def list_asset_categories_tool() -> list:
    """Return all asset-category labels available in the database.

    Returns:
        A list of asset-category labels (``list[str]``).
    """

    return list_asset_categories()


@_tool
def get_investment_amount_tool(
    company_name: str,
    period_label: str,
    category_label: str,
) -> int:
    """Return the investment *amount* (in thousands of USD) that corresponds
    to the specified tuple ``(company, period, asset-category)``.

    Args:
        company_name: Name of the company (case-insensitive).
        period_label: Reporting or transaction period (exact label).
        category_label: Asset-category label (case-insensitive).

    Returns:
        Amount recorded in the disclosure (``int`` – thousands USD).
    """

    return get_investment_amount(company_name, period_label, category_label)


@_tool
def compute_total_investments_tool(company_name: str, period_label: str) -> int:
    """Return the *total real estate investments* figure for the specified
    company and period.

    Args:
        company_name: Name of the company.
        period_label: Reporting / transaction period.

    Returns:
        The total-investment amount (``int`` – thousands USD).
    """

    return compute_total_investments(company_name, period_label)


@_tool
def list_audit_adjustments_tool(company_name: str, period_label: str) -> list:
    """Return the set of audit-trail adjustments linked to all investments
    that belong to ``(company, period)``.

    Args:
        company_name: Name of the company.
        period_label: Reporting / transaction period.

    Returns:
        A list of adjustment amounts (``list[int]``).  These numbers are
        *not* required to answer the primary question; they exist only as
        potential distractions.
    """

    return list_audit_adjustments(company_name, period_label)


@_tool
def format_percentage_tool(
    numerator: int,
    denominator: int,
    decimal_places: int = 1,
) -> str:
    """Format the ratio ``numerator / denominator`` as a percentage string.

    Args:
        numerator: Numerator of the ratio.
        denominator: Denominator of the ratio (must be non-zero).
        decimal_places: Number of decimal places to include (default: 1).

    Returns:
        Percentage string, e.g. ``"96.4%"``.
    """

    return format_percentage(numerator, denominator, decimal_places)


# ---------------------------------------------------------------------------
#  Build a *ToolCallingAgent* wired to the tools defined above
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    tool_funcs = [
        list_companies_tool,
        list_periods_for_company_tool,
        list_asset_categories_tool,
        get_investment_amount_tool,
        compute_total_investments_tool,
        list_audit_adjustments_tool,
        format_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_funcs,
        model=model,
        max_steps=12,
        verbosity_level=2,  # concise console output; full JSON saved separately
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
#  CLI entry-point – run the agent with the supplied system prompt
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the detailed agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name recognised by OpenAI")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (fallback to env-var if omitted)")
    parser.add_argument("--api_base", default=None, help="Custom base URL for OpenAI-compatible endpoints")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and execute agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    trace_payload = {
        "final_answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(trace_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
