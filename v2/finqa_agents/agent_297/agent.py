import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional, Any

# ---------------------------------------------------------------------------
# smolagents dependencies
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as register_tool
except ImportError as e:  # pragma: no cover – runtime env expected to have it
    raise ImportError(
        "The 'smolagents' package is required to run this agent. Install it via\n"
        "  pip install smolagents\n"
        "before executing this script."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from our augmented tool module
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    get_company_id,
    list_debt_categories,
    get_category_id,
    get_debt_records,
    get_debt_amount,
    get_top_n_debt_for_company_category,
    calculate_percent_higher,
    format_percent,
    get_average_debt_for_company,
    get_total_debt_by_year,
    get_random_financial_quote,
)

###############################################################################
# Wrapper functions – each registered as a smolagents Tool                   #
# smolagents inspects type hints **and** Google-style docstrings to derive   #
# a JSON schema for arguments.  Therefore every docstring below explicitly   #
# documents all parameters and the return value.                             #
###############################################################################


@register_tool
def list_companies_tool() -> List[str]:
    """Return every company name present in the database.

    Returns:
        A list of company names sorted alphabetically.
    """
    return list_companies()


@register_tool
def get_company_id_tool(company_name: str) -> Optional[int]:
    """Translate a company name to its internal surrogate ID.

    Args:
        company_name: The exact company name whose ID is requested.

    Returns:
        The integer ID for *company_name*, or ``None`` when the company is not
        found in the database.
    """
    return get_company_id(company_name)


@register_tool
def list_debt_categories_tool() -> List[str]:
    """Return all debt-category descriptions available in the database.

    Returns:
        A list of debt-category description strings sorted alphabetically.
    """
    return list_debt_categories()


@register_tool
def get_category_id_tool(description: str) -> Optional[int]:
    """Translate a debt-category description to its internal surrogate ID.

    Args:
        description: The textual description of the debt category (e.g.,
            ``"Long-term Maturity"``).

    Returns:
        The integer category ID, or ``None`` if the description does not exist.
    """
    return get_category_id(description)


@register_tool
def get_debt_records_tool(
    company_id: int,
    category_id: int,
    start_year: Optional[int] = None,
    end_year: Optional[int] = None,
) -> List[Tuple[int, int]]:
    """Fetch (year, amount_thousands) tuples for a company/category slice.

    Args:
        company_id: Surrogate ID of the company as obtained via
            ``get_company_id_tool``.
        category_id: Surrogate ID of the debt category as obtained via
            ``get_category_id_tool``.
        start_year: (optional) Earliest fiscal year to include.
        end_year:   (optional) Latest fiscal year to include.

    Returns:
        A list of tuples ``(year, amount_thousands)`` ordered by fiscal year.
    """
    return get_debt_records(company_id, category_id, start_year, end_year)


@register_tool
def get_debt_amount_tool(
    company_id: int,
    category_id: int,
    fiscal_year: int,
) -> Optional[int]:
    """Return the debt amount for a single (company, category, year) triple.

    Args:
        company_id: Company surrogate ID.
        category_id: Debt-category surrogate ID.
        fiscal_year: 4-digit fiscal year.

    Returns:
        The amount in thousands of dollars, or ``None`` if not available.
    """
    return get_debt_amount(company_id, category_id, fiscal_year)


@register_tool
def get_top_n_debt_for_company_category_tool(
    company_name: str,
    category_description: str,
    n: int = 2,
) -> List[Tuple[int, int]]:
    """Return the *n* years with the largest debt amounts for a filter pair.

    Args:
        company_name: Company name to filter by.
        category_description: Debt-category description to filter by.
        n: Number of top years to return (default ``2``).

    Returns:
        A list of tuples ``(year, amount_thousands)`` ordered from highest to
        lower amounts.  Returns an empty list when no data are found.
    """
    return get_top_n_debt_for_company_category(company_name, category_description, n)


@register_tool
def calculate_percent_higher_tool(
    bigger: int,
    smaller: int,
    round_result: bool = True,
) -> float:
    """Calculate how many percent *bigger* exceeds *smaller*.

    Args:
        bigger: The larger numeric value.
        smaller: The smaller numeric value (must be non-zero).
        round_result: When ``True`` (default) the result is rounded to the
            nearest whole percent.

    Returns:
        The percentage difference as a float (e.g., ``304.0``).
    """
    return calculate_percent_higher(bigger, smaller, round_result)


@register_tool
def format_percent_tool(value: float) -> str:
    """Format a numeric percentage, appending a trailing '%' sign.

    Args:
        value: Numeric percentage value (e.g., ``304`` or ``304.0``).

    Returns:
        A human-readable string such as ``"304%"``.
    """
    return format_percent(value)


# --------------------- Optional / distraction tools -------------------------


@register_tool
def get_average_debt_for_company_tool(
    company_name: str,
    category_description: Optional[str] = None,
) -> Optional[float]:
    """Return the average debt amount for a company, optionally per category.

    Args:
        company_name: Name of the company of interest.
        category_description: When provided, restrict the average to this
            debt category.  When omitted, all categories are averaged.

    Returns:
        The average debt amount (thousands of dollars) or ``None`` when no
        records exist.
    """
    return get_average_debt_for_company(company_name, category_description)


@register_tool
def get_total_debt_by_year_tool(company_name: str, fiscal_year: int) -> Optional[int]:
    """Return the **total** debt across all categories for one company & year.

    Args:
        company_name: Company name.
        fiscal_year: 4-digit fiscal year.

    Returns:
        The total debt amount in thousands of dollars, or ``None`` if no data.
    """
    return get_total_debt_by_year(company_name, fiscal_year)


@register_tool
def get_random_financial_quote_tool() -> str:
    """Return a random inspirational finance quote (pure distraction).

    Returns:
        A single-line quote string that is **not** useful for answering the
        target question.
    """
    return get_random_financial_quote()


###############################################################################
# Agent construction                                                          #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired up to the above tools.

    Args:
        model_name: Identifier of the chat model to use (e.g., ``"gpt-3.5-turbo-0613"``).
        api_key: API key for the model provider (if required).
        api_base: Optional alternative base URL for the API endpoint.

    Returns:
        A ready-to-run ``ToolCallingAgent`` instance.
    """
    tool_objects: List[Tool] = [
        list_companies_tool,
        get_company_id_tool,
        list_debt_categories_tool,
        get_category_id_tool,
        get_debt_records_tool,
        get_debt_amount_tool,
        get_top_n_debt_for_company_category_tool,
        calculate_percent_higher_tool,
        format_percent_tool,
        # Optional / noise tools
        get_average_debt_for_company_tool,
        get_total_debt_by_year_tool,
        get_random_financial_quote_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,  # include internal reasoning in verbose log
        return_full_result=True,
    )


###############################################################################
# Command-line interface                                                      #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the tool-enhanced LLM agent and store its outputs on disk."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store reasoning & tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional alternate API base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)  # smolagents ConversationResult

    final_answer: str = result.output.strip()

    # 3️⃣  Persist the concise answer
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # 4️⃣  Persist verbose reasoning & tool-call history for debugging
    verbose_messages: List[Any] = [
        (m.model_dump() if hasattr(m, "model_dump") else str(m)) for m in result.messages
    ]
    verbose_payload = {
        "output": result.output,
        "messages": verbose_messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
