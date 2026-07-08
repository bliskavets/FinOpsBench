import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents -------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – required in evaluation env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "    pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (augmented toolset) -------------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id,
    get_fiscal_year_id,
    list_debt_item_descriptions,
    get_debt_item_id,
    get_debt_amount,
    calculate_percentage,
    get_total_debt_for_company_year,  # distractor – included intentionally
)

###############################################################################
# Wrap each domain function as a smolagents Tool                              #
###############################################################################

@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Return the internal identifier for a given company.

    Args:
        company_name: The exact or case-insensitive name of the company (e.g.,
            "Kinder Morgan").

    Returns:
        The integer *company_id* used by the database for the supplied company.
    """
    return get_company_id(company_name)


@_make_tool
def get_fiscal_year_id_tool(year: int) -> int:
    """Return the internal identifier for a fiscal year.

    Args:
        year: Calendar year that corresponds to the fiscal year (e.g., 2013).

    Returns:
        The integer *fiscal_year_id* used by the database.
    """
    return get_fiscal_year_id(year)


@_make_tool
def list_debt_item_descriptions_tool(company_id: int, fiscal_year_id: int) -> List[str]:
    """List all debt-item descriptions for a company / fiscal-year pair.

    Args:
        company_id: Internal id of the company obtained via *get_company_id*.
        fiscal_year_id: Internal id of the fiscal year obtained via
            *get_fiscal_year_id*.

    Returns:
        An alphabetically-sorted list of debt-item description strings.
    """
    return list_debt_item_descriptions(company_id, fiscal_year_id)


@_make_tool
def get_debt_item_id_tool(company_id: int, fiscal_year_id: int, description_keyword: str) -> int:
    """Retrieve the debt-item id whose description contains the keyword.

    Args:
        company_id: Internal company identifier.
        fiscal_year_id: Internal fiscal-year identifier.
        description_keyword: Case-insensitive substring to search for within
            the debt-item description.

    Returns:
        The integer *debt_item_id* of the first matching row.
    """
    return get_debt_item_id(company_id, fiscal_year_id, description_keyword)


@_make_tool
def get_debt_amount_tool(debt_item_id: int, column_index: int = 1) -> float:
    """Return the numerical amount (USD millions) for a debt item.

    Args:
        debt_item_id: Identifier of the debt item (obtained from
            *get_debt_item_id*).
        column_index: Which table column to fetch (1 for first column, 2 for
            second). Defaults to 1.

    Returns:
        The amount in *millions* of USD (may be negative).
    """
    return get_debt_amount(debt_item_id, column_index)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float, decimal_places: int = 1) -> str:
    """Compute *numerator / denominator* as a percentage string.

    Args:
        numerator: The value constituting the numerator.
        denominator: The value constituting the denominator (must be non-zero).
        decimal_places: Number of decimal places to keep after truncation
            toward zero. Defaults to 1.

    Returns:
        A string such as "-12.2%" representing the truncated percentage.
    """
    return calculate_percentage(numerator, denominator, decimal_places)


@_make_tool
def get_total_debt_for_company_year_tool(company_name: str, year: int, column_index: int = 1) -> float:
    """Return the *aggregate* debt amount for a company and fiscal year.

    NOTE: This tool is not required for the optimal plan but is provided to
    increase the search space for an agent.

    Args:
        company_name: Name of the company (e.g., "Kinder Morgan").
        year: Fiscal year as a four-digit integer (e.g., 2013).
        column_index: Which column to sum; 1 (default) or 2.

    Returns:
        The sum of all debt amounts (in millions USD) matching the filters.
    """
    return get_total_debt_for_company_year(company_name, year, column_index)


###############################################################################
# Build ToolCallingAgent                                                     #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and configure a *smolagents* ToolCallingAgent.

    Args:
        model_name: ID of the OpenAI chat model (e.g., "gpt-3.5-turbo-0613").
        api_key:    OpenAI API key or equivalent.
        api_base:   Alternate API base URL if using a proxy / Azure endpoint.

    Returns:
        A ready-to-use ToolCallingAgent instance wired to our finance tools.
    """
    tool_suite = [
        get_company_id_tool,
        get_fiscal_year_id_tool,
        list_debt_item_descriptions_tool,
        get_debt_item_id_tool,
        get_debt_amount_tool,
        calculate_percentage_tool,
        get_total_debt_for_company_year_tool,  # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_suite,
        model=model,
        max_steps=12,          # 7-hop optimal plan + breathing room
        verbosity_level=1,     # compact reasoning for verbose output
        return_full_result=True,
    )


###############################################################################
# Main CLI entry-point                                                       #
###############################################################################

def main() -> None:  # noqa: D401 – simple runner
    """Run the LLM agent on the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & invoke agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist results
    Path(args.output).write_text(result.output.strip())
    verbose_payload = {
        "output": result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
