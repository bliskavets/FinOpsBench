import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation container must provide it
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions imported from the *augmented* toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_companies,
    get_company_id,
    list_categories_for_company,
    get_category_id,
    list_cost_categories,
    list_fiscal_years,
    get_fiscal_year_id,
    list_currencies,
    get_currency_id,
    get_capitalized_cost,
    get_total_costs_for_company_year,
    retrieve_random_commentary,
)

###############################################################################
#                              TOOL WRAPPERS                                  #
# Each wrapper exposes a single function to the LLM.  The docstring **must**  #
# include "Args:" / "Returns:" sections so that smolagents can generate a     #
# JSON schema from it.                                                         #
###############################################################################


@_make_tool
def list_all_companies_tool() -> List[str]:
    """Return the full list of company names present in the database.

    Returns:
        A list of company names sorted alphabetically.
    """
    return list_all_companies()


@_make_tool
def get_company_id_tool(company_name: str) -> Optional[int]:
    """Translate *company_name* to its internal identifier.

    Args:
        company_name: Exact company name (case-insensitive match recommended).

    Returns:
        Surrogate key of the company or ``None`` if not found.
    """
    return get_company_id(company_name)


@_make_tool
def list_categories_for_company_tool(company_id: int) -> List[str]:
    """List all cost-category names that have data for *company_id*.

    Args:
        company_id: Surrogate key returned by ``get_company_id_tool``.

    Returns:
        Alphabetically-sorted category names related to the company.
    """
    return list_categories_for_company(company_id)


@_make_tool
def get_category_id_tool(category_name: str) -> Optional[int]:
    """Map a cost-category name to its internal identifier.

    Args:
        category_name: Exact category label (e.g., "net capitalized costs").

    Returns:
        Surrogate key of the category or ``None`` if not present.
    """
    return get_category_id(category_name)


@_make_tool
def list_cost_categories_tool() -> List[str]:
    """Return every cost category present in the warehouse.

    Returns:
        List of category names sorted alphabetically.
    """
    return list_cost_categories()


@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return all fiscal years stored in the database.

    Returns:
        Sorted list of calendar years (e.g., [2016, 2017, 2018]).
    """
    return list_fiscal_years()


@_make_tool
def get_fiscal_year_id_tool(year: int) -> Optional[int]:
    """Translate a calendar *year* to its surrogate key.

    Args:
        year: Calendar year (e.g., 2018).

    Returns:
        Internal identifier for the year or ``None`` if absent.
    """
    return get_fiscal_year_id(year)


@_make_tool
def list_currencies_tool() -> List[str]:
    """Return ISO currency codes available in the data warehouse.

    Returns:
        List of currency codes such as ["CAD", "USD"].
    """
    return list_currencies()


@_make_tool
def get_currency_id_tool(code: str) -> Optional[int]:
    """Map an ISO currency *code* to its surrogate key.

    Args:
        code: ISO currency code (e.g., "USD").

    Returns:
        Surrogate key for the currency or ``None`` if not found.
    """
    return get_currency_id(code)


@_make_tool
def get_capitalized_cost_tool(
    company_id: int,
    category_id: int,
    fiscal_year_id: int,
    currency_code: str = "USD",
) -> Optional[int]:
    """Return the amount for a single (company, category, year, currency) tuple.

    Args:
        company_id: Identifier obtained via ``get_company_id_tool``.
        category_id: Identifier obtained via ``get_category_id_tool``.
        fiscal_year_id: Identifier from ``get_fiscal_year_id_tool``.
        currency_code: ISO code, default "USD".

    Returns:
        Amount in whole currency units or ``None`` if the record is missing.
    """
    return get_capitalized_cost(company_id, category_id, fiscal_year_id, currency_code)


# ------------------------- Optional / distractor tools ------------------------- #
@_make_tool
def get_total_costs_for_company_year_tool(
    company_id: int,
    fiscal_year_id: int,
    currency_code: str = "USD",
) -> Optional[int]:
    """Return the *sum* of all categories for a company in a fiscal year.

    Args:
        company_id: Company identifier.
        fiscal_year_id: Fiscal year identifier.
        currency_code: ISO code; default "USD".

    Returns:
        Aggregate amount or ``None`` if no data.
    """
    return get_total_costs_for_company_year(company_id, fiscal_year_id, currency_code)


@_make_tool
def retrieve_random_commentary_tool() -> str:
    """Return a narrative footnote unrelated to quantitative analysis.

    Returns:
        A boiler-plate commentary string.
    """
    return retrieve_random_commentary()

###############################################################################
#                             AGENT CONSTRUCTION                              #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ``ToolCallingAgent`` wired with the wrapped tools.

    Args:
        model_name: Chat model identifier (e.g., ``"gpt-3.5-turbo-0613"``).
        api_key:    API key, if required by the backend.
        api_base:   Custom API base URL.

    Returns:
        Configured ``ToolCallingAgent`` instance.
    """

    tool_set = [
        list_all_companies_tool,
        get_company_id_tool,
        list_categories_for_company_tool,
        get_category_id_tool,
        list_cost_categories_tool,
        list_fiscal_years_tool,
        get_fiscal_year_id_tool,
        list_currencies_tool,
        get_currency_id_tool,
        get_capitalized_cost_tool,
        get_total_costs_for_company_year_tool,
        retrieve_random_commentary_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_set,
        model=model,
        max_steps=12,
        verbosity_level=20,  # high verbosity for debugging
        return_full_result=True,
    )

###############################################################################
#                               CLI ENTRY-POINT                               #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="System prompt path")
    parser.add_argument("--output", required=True, help="File to store the agent's answer")
    parser.add_argument("--output_verbose", required=True, help="File to store full reasoning trace (JSON)")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key if required")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and invoke agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "answer": final_answer,
        "messages": [
            msg.model_dump() if hasattr(msg, "model_dump") else str(msg) for msg in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
