import argparse
import json
from pathlib import Path
from typing import Any, List, Optional, Tuple

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_company_id,
    list_commitment_types_for_company,
    get_commitment_type_id,
    get_schedule_amount,
    total_commitment_amount,
    get_recent_credit_rating,
    get_covenant_limit,
    list_all_companies,
    describe_commitment_type,
)

# ===========================================================================
# Tool wrappers – ALL functions now include explicit return-type annotations
# ===========================================================================


@_make_tool
def find_company_id_tool(company_name: str) -> Optional[int]:
    """Return the internal numeric ID of *company_name* (case-insensitive).

    Args:
        company_name: Company name such as "NIKE, Inc.".

    Returns:
        The primary-key ID if the company exists, otherwise ``None``.
    """
    return find_company_id(company_name)


@_make_tool
def list_commitment_types_for_company_tool(company_id: int) -> List[str]:
    """List commitment descriptions tracked for *company_id*.

    Args:
        company_id: ID obtained from ``find_company_id_tool``.

    Returns:
        Alphabetically sorted list of commitment-type descriptions.
    """
    return list_commitment_types_for_company(company_id)


@_make_tool
def get_commitment_type_id_tool(company_id: int, description: str) -> Optional[int]:
    """Translate (*company_id*, *description*) → *commitment_type_id*.

    Args:
        company_id: Internal company identifier.
        description: Commitment description, e.g. "capital leases".

    Returns:
        The internal commitment-type ID or ``None`` if absent.
    """
    return get_commitment_type_id(company_id, description)


@_make_tool
def get_schedule_amount_tool(commitment_type_id: int, fiscal_year: int) -> Optional[float]:
    """Return scheduled amount (millions USD) for a fiscal year.

    Args:
        commitment_type_id: Result of ``get_commitment_type_id_tool``.
        fiscal_year: Four-digit fiscal year (e.g. 2016) or 9999 for thereafter.

    Returns:
        Amount in millions of USD, or ``None`` if not found.
    """
    return get_schedule_amount(commitment_type_id, fiscal_year)


@_make_tool
def total_commitment_amount_tool(commitment_type_id: int) -> Optional[float]:
    """Sum scheduled amounts across *all* fiscal years.

    Args:
        commitment_type_id: Result of ``get_commitment_type_id_tool``.

    Returns:
        Total amount in millions of USD, or ``None`` if no data.
    """
    return total_commitment_amount(commitment_type_id)

# ---------------------------------------------------------------------------
# Supplementary / distraction tools (still exposed, not required for answer)
# ---------------------------------------------------------------------------


@_make_tool
def get_recent_credit_rating_tool(company_name: str, agency: str = "S&P") -> Optional[str]:
    """Return the most recent rating for *company_name* from *agency*.

    Args:
        company_name: Company name to query.
        agency: Rating agency (default "S&P").

    Returns:
        Rating string such as "AA-", or ``None`` if absent.
    """
    return get_recent_credit_rating(company_name, agency)


@_make_tool
def get_covenant_limit_tool(company_name: str, covenant: str) -> Optional[str]:
    """Fetch the textual covenant limit for *company_name*.

    Args:
        company_name: Target company.
        covenant: Covenant description.

    Returns:
        Covenant limit text, or ``None`` if not present.
    """
    return get_covenant_limit(company_name, covenant)


@_make_tool
def list_all_companies_tool() -> List[str]:
    """Return every company name stored in the database.

    Returns:
        Alphabetically sorted list of company names.
    """
    return list_all_companies()


@_make_tool
def describe_commitment_type_tool(company_id: int, description: str) -> Optional[Tuple[int, List[int]]]:
    """Return ``(commitment_type_id, [fiscal_years])`` metadata tuple.

    Args:
        company_id: Internal company identifier.
        description: Commitment description.

    Returns:
        Tuple with ID and list of fiscal years, or ``None`` if absent.
    """
    return describe_commitment_type(company_id, description)


# ---------------------------------------------------------------------------
# Agent construction helper
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ``ToolCallingAgent`` wired to all tool wrappers."""

    tool_objs = [
        find_company_id_tool,
        list_commitment_types_for_company_tool,
        get_commitment_type_id_tool,
        get_schedule_amount_tool,
        total_commitment_amount_tool,
        # Decoy helpers
        get_recent_credit_rating_tool,
        get_covenant_limit_tool,
        list_all_companies_tool,
        describe_commitment_type_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,
        verbosity_level=1,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # pragma: no cover
    parser = argparse.ArgumentParser(description="Run the financial QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (if any)")
    parser.add_argument("--output", required=True, help="Path to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="Path to write full reasoning JSON")
    args = parser.parse_args()

    # 1️⃣ Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣ Build and run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    final_answer = str(run_result.output).strip() if hasattr(run_result, "output") else str(run_result).strip()
    verbose_payload = {
        "output": getattr(run_result, "output", final_answer),
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in getattr(run_result, "messages", [])
        ],
    }

    # 3️⃣ Persist results
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()