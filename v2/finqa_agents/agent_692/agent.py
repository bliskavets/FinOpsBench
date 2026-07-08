import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# smolagents dependencies ----------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – evaluation infra will have it
    raise ImportError(
        "The 'smolagents' Python package is required. Install via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic – wrap the functions from *tools_augmented.py* so that
# smolagents recognises them as callable Tools.  Every wrapper MUST have full
# type-hints (both parameters *and* return type) otherwise the @tool decorator
# raises an exception.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies as _list_companies,
    get_company_id as _get_company_id,
    list_company_plans as _list_company_plans,
    list_plan_years as _list_plan_years,
    get_plan_liability as _get_plan_liability,
    calculate_ratio as _calculate_ratio,
    # purely distracting helpers
    list_currencies as _list_currencies,
    get_usd_rate as _get_usd_rate,
)

###############################################################################
# Primary tools (actually useful for solving the benchmark question)          #
###############################################################################


@_tool
def list_companies() -> List[str]:
    """Return the names of all companies represented in the dataset.

    Returns:
        A list of company names sorted alphabetically.
    """
    return _list_companies()


@_tool
def get_company_id(company_name: str) -> int:
    """Translate a company name into its internal numeric identifier.

    Args:
        company_name: The official company name exactly as returned by
            `list_companies()` (e.g., "Mastercard").

    Returns:
        The `company_id` used as a foreign-key in other tables.
    """
    return _get_company_id(company_name)


@_tool
def list_company_plans(company_id: int, plan_type: Optional[str] = None) -> List[Tuple[int, str, str]]:  # noqa: E501
    """List benefit plans for a given company.

    Args:
        company_id: The numeric identifier obtained from `get_company_id()`.
        plan_type: Optional filter such as "Severance", "Pension", etc.  If
            omitted, *all* plans for the company are returned.

    Returns:
        A list of tuples `(plan_id, plan_name, plan_type)` sorted by `plan_id`.
    """
    return _list_company_plans(company_id, plan_type=plan_type)


@_tool
def list_plan_years(plan_id: int) -> List[int]:
    """Return all fiscal years with recorded liabilities for the given plan.

    Args:
        plan_id: Identifier of the benefit plan (from `list_company_plans`).

    Returns:
        A list of integer fiscal years in ascending order.
    """
    return _list_plan_years(plan_id)


@_tool
def get_plan_liability(plan_id: int, fiscal_year: int) -> int:
    """Retrieve the USD liability for a benefit plan in a particular year.

    Args:
        plan_id: Identifier of the benefit plan.
        fiscal_year: Four-digit fiscal year (e.g., 2008).

    Returns:
        The accrued liability expressed in whole U.S. dollars.
    """
    return _get_plan_liability(plan_id, fiscal_year)


@_tool
def calculate_ratio(numerator: int, denominator: int, decimals: int = 2) -> str:
    """Compute `numerator / denominator` and format the result.

    Args:
        numerator: The dividend in the ratio.
        denominator: The divisor in the ratio.
        decimals: Number of decimal places to include in the formatted string
            (default = 2).

    Returns:
        A string containing the ratio rounded to *decimals* places.
    """
    return _calculate_ratio(numerator, denominator, decimals=decimals)

###############################################################################
# Supplementary / distractor tools                                            #
###############################################################################


@_tool
def list_currencies() -> List[str]:
    """Return ISO currency codes present in the database (distraction).

    Returns:
        List of three-letter ISO currency codes.
    """
    return _list_currencies()


@_tool
def get_usd_rate(iso_code: str) -> float:
    """Return the USD conversion rate for the specified currency (distraction).

    Args:
        iso_code: Three-letter ISO currency code (e.g., "EUR").

    Returns:
        The amount of *foreign* currency equal to one U.S. dollar as of the
        database snapshot date.
    """
    return _get_usd_rate(iso_code)


# ---------------------------------------------------------------------------
# Helper to build a ToolCallingAgent instance
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a smolagents.ToolCallingAgent ready to run."""

    tool_objects = [
        list_companies,
        get_company_id,
        list_company_plans,
        list_plan_years,
        get_plan_liability,
        calculate_ratio,
        # distractors
        list_currencies,
        get_usd_rate,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=0,  # full trace still returned, just not printed
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point ------------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Run the financial QA agent (severance-ratio benchmark)")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call trace",
    )
    args = parser.parse_args()

    # 1️⃣  Load system prompt ------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent -------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs ---------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        # fall back to `str()` if `model_dump()` not available (depends on pydantic v2)
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
