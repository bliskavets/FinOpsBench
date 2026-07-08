import argparse
import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from smolagents import Tool, ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as make_tool

# ---------------------------------------------------------------------------
# Domain-level helper functions (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_company_id,
    list_companies_in_sector,
    list_award_programs,
    get_program_id_by_name,
    list_grants,
    get_total_shares_in_year,
    get_valuation,
    get_latest_valuation_for_program,
    calculate_dollar_value,
    convert_to_millions,
    describe_schema,
)

# ---------------------------------------------------------------------------
# Thin wrappers that expose the helpers as *tools* for the LLM agent.
# Every function MUST have an explicit return-type annotation for smolagents.
# ---------------------------------------------------------------------------

@make_tool
def find_company_id_tool(legal_name: str) -> Optional[int]:
    """Return the internal numeric company id for an **exact** legal name.

    Args:
        legal_name: Full legal company name (case-sensitive).

    Returns:
        The integer id if found, otherwise ``None``.
    """
    return find_company_id(legal_name)


@make_tool
def list_companies_in_sector_tool(sector: str) -> List[str]:
    """List company names that operate in a specified *sector*.

    Args:
        sector: Sector name, e.g. "Insurance".

    Returns:
        A list of company legal names (may be empty).
    """
    return list_companies_in_sector(sector)


@make_tool
def list_award_programs_tool(company_id: int, award_type: Optional[str] = None) -> List[Dict]:  # type: ignore
    """List award-compensation programs for a company.

    Args:
        company_id: Primary-key id from ``companies`` table.
        award_type: Optional filter such as "PSU", "RSU", "Option".

    Returns:
        A list of dictionaries with keys ``program_id``, ``program_name``, ``award_type``.
    """
    return list_award_programs(company_id, award_type)


@make_tool
def get_program_id_by_name_tool(company_id: int, partial_name: str) -> Optional[int]:
    """Retrieve a program id whose name *contains* the supplied substring.

    Args:
        company_id: Company identifier.
        partial_name: Sub-string to match inside ``program_name``.

    Returns:
        Matching ``program_id`` or ``None``.
    """
    return get_program_id_by_name(company_id, partial_name)


@make_tool
def list_grants_tool(program_id: int, grant_year: Optional[int] = None) -> List[Dict]:  # type: ignore
    """List grants within an award program.

    Args:
        program_id: Award program identifier.
        grant_year: Optional calendar year filter.

    Returns:
        A list of dictionaries describing each grant.
    """
    return list_grants(program_id, grant_year)


@make_tool
def get_total_shares_in_year_tool(company_id: int, year: int) -> int:
    """Return the aggregate shares granted by a company in a year.

    Args:
        company_id: Company identifier.
        year: Fiscal year.

    Returns:
        Total shares granted (integer).
    """
    return get_total_shares_in_year(company_id, year)


@make_tool
def get_valuation_tool(grant_id: int, valuation_type: str = "GrantDate") -> Optional[float]:
    """Fetch the fair-value per share for a grant and valuation type.

    Args:
        grant_id: Identifier of the grant.
        valuation_type: Valuation label – default "GrantDate".

    Returns:
        Fair value per share in USD, or ``None`` if not present.
    """
    return get_valuation(grant_id, valuation_type)


@make_tool
def get_latest_valuation_for_program_tool(program_id: int) -> Optional[Tuple[int, float]]:  # type: ignore
    """Return the most recent valuation tuple for a program (decoy helper).

    Args:
        program_id: Award program identifier.

    Returns:
        ``(grant_id, fair_value)`` or ``None``.
    """
    return get_latest_valuation_for_program(program_id)


@make_tool
def calculate_dollar_value_tool(shares: int, fair_value_per_share: float) -> float:
    """Multiply *shares* by *fair_value_per_share*.

    Args:
        shares: Number of shares.
        fair_value_per_share: Dollar value of one share.

    Returns:
        Total dollar value (float).
    """
    return calculate_dollar_value(shares, fair_value_per_share)


@make_tool
def convert_to_millions_tool(amount_usd: float, decimals: int = 1) -> float:
    """Convert a USD amount to millions and round.

    Args:
        amount_usd: Raw dollar amount.
        decimals: Number of decimals to round to (default 1).

    Returns:
        Amount expressed in millions of USD.
    """
    return convert_to_millions(amount_usd, decimals)


@make_tool
def describe_schema_tool() -> str:
    """Return the SQL schema definition for debugging / exploration.

    Returns:
        DDL text of all tables.
    """
    return describe_schema()


# ---------------------------------------------------------------------------
# Agent construction helper
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a ToolCallingAgent wired with all tools."""

    tools: List[Tool] = [
        find_company_id_tool,
        list_companies_in_sector_tool,
        list_award_programs_tool,
        get_program_id_by_name_tool,
        list_grants_tool,
        get_total_shares_in_year_tool,
        get_valuation_tool,
        get_latest_valuation_for_program_tool,
        calculate_dollar_value_tool,
        convert_to_millions_tool,
        describe_schema_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=0,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
