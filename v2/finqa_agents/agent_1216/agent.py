import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents.tools import tool as _make_tool
from smolagents import ToolCallingAgent

# ---------------------------------------------------------------------------
# Domain-level helpers (imported from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_company_names,
    get_company_id_by_name,
    list_fiscal_years,
    get_fiscal_year_id,
    list_tax_reconciliation_categories,
    get_tax_reconciliation_header_id,
    list_reconciliation_line_labels,
    get_line_amount,
    calculate_percentage_change,
    get_currency_rate,  # <- deliberately a distractor
)

###############################################################################
#  smolagents requires well-formed docstrings with explicit **Args** sections  #
###############################################################################

@_make_tool
def list_company_names_tool() -> List[str]:
    """Return every company name available in the database.

    Returns:
        A list of company names sorted alphabetically.
    """
    return list_company_names()


@_make_tool
def get_company_id_by_name_tool(name: str) -> int:
    """Resolve the internal **company ID** for a given company *name*.

    Args:
        name: The company name exactly as stored in the database (e.g., "Celanese").

    Returns:
        The primary-key of the requested company.
    """
    return get_company_id_by_name(name)


@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """List every fiscal year present in the database.

    Returns:
        A list of integers representing calendar years (ascending order).
    """
    return list_fiscal_years()


@_make_tool
def get_fiscal_year_id_tool(year: int) -> int:
    """Convert a calendar *year* to its internal **fiscal_year** ID.

    Args:
        year: The calendar year (e.g., 2007).

    Returns:
        The primary-key of the matching row in *fiscal_year*.
    """
    return get_fiscal_year_id(year)


@_make_tool
def list_tax_reconciliation_categories_tool(company_id: int, fiscal_year_id: int) -> List[str]:
    """List reconciliation *categories* for a (company, year) pair.

    Args:
        company_id: Primary-key of the company.
        fiscal_year_id: Primary-key of the fiscal year.

    Returns:
        A list of category strings (e.g., "unrecognized_tax_benefits").
    """
    return list_tax_reconciliation_categories(company_id, fiscal_year_id)


@_make_tool
def get_tax_reconciliation_header_id_tool(company_id: int, fiscal_year_id: int, category: str) -> int:
    """Return the header ID that groups all line items for a reconciliation.

    Args:
        company_id: Primary-key of the company.
        fiscal_year_id: Primary-key of the fiscal year.
        category: Reconciliation category name (case-sensitive).

    Returns:
        The primary-key of the header row.
    """
    return get_tax_reconciliation_header_id(company_id, fiscal_year_id, category)


@_make_tool
def list_reconciliation_line_labels_tool(header_id: int) -> List[str]:
    """List the descriptive *labels* under a reconciliation header.

    Args:
        header_id: Primary-key of the reconciliation header.

    Returns:
        A list of label strings (e.g., "balance as of january 1").
    """
    return list_reconciliation_line_labels(header_id)


@_make_tool
def get_line_amount_tool(header_id: int, label_keyword: str) -> float:
    """Return the numeric *amount* for a specific line item.

    Args:
        header_id: Primary-key of the reconciliation header.
        label_keyword: Beginning of the label to match (case-insensitive).

    Returns:
        The monetary amount stored for the first matching line item.
    """
    return get_line_amount(header_id, label_keyword)


@_make_tool
def calculate_percentage_change_tool(start_value: float, end_value: float) -> float:
    """Compute the percentage change between two numeric values.

    Args:
        start_value: Opening value.
        end_value: Closing value.

    Returns:
        The percentage change computed as ((end − start) / start) × 100.
    """
    return calculate_percentage_change(start_value, end_value)


# -------------------------- Distractor tool ---------------------------------
@_make_tool
def get_currency_rate_tool(currency_code: str, year: int) -> float:
    """Return the FX rate to USD for a currency in a specific year.

    This tool is **not** required for the optimal solution but is provided to
    increase the search space.

    Args:
        currency_code: Three-letter ISO currency code (e.g., "EUR").
        year: Calendar year of interest.

    Returns:
        The rate (float) that converts the currency to USD.
    """
    return get_currency_rate(currency_code, year)


###############################################################################
#                            Agent factory                                    #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct a *ToolCallingAgent* wired to all tools defined above.

    Args:
        model_name: Identifier of the chat-completion model (e.g., "gpt-3.5-turbo").
        api_key: Secret key for the model provider (may be ``None`` if already
            set in the environment).
        api_base: Alternate API base URL (optional).

    Returns:
        A configured ToolCallingAgent instance ready to process prompts.
    """
    tool_objects = [
        list_company_names_tool,
        get_company_id_by_name_tool,
        list_fiscal_years_tool,
        get_fiscal_year_id_tool,
        list_tax_reconciliation_categories_tool,
        get_tax_reconciliation_header_id_tool,
        list_reconciliation_line_labels_tool,
        get_line_amount_tool,
        calculate_percentage_change_tool,
        get_currency_rate_tool,  # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        return_full_result=True,
    )


###############################################################################
#                              CLI wrapper                                    #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial-analysis agent on a given prompt.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional).")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional).")
    args = parser.parse_args()

    # 1️⃣  Load system prompt -------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent ----------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs ---------------------------------------------------
    Path(args.output).write_text(run_result.output.strip())

    verbose_payload = {
        "output": run_result.output,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
