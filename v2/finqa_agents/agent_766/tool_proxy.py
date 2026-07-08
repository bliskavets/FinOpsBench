from __future__ import annotations

"""tool_proxy.py

Expose the exact same helper functions defined in *tools_augmented.py* to the
*smolagents* runtime so that `agent_runner.py` can import a single `TOOLS`
list and pass it straight to `ToolCallingAgent`.

Each wrapper is decorated with `@_make_tool`, converting the plain Python
callables into *smolagents* `Tool` objects that carry JSON-schema metadata
(derived from the docstrings) required for automatic argument validation.

The public contract expected by `agent_runner.py` is a top-level variable
`TOOLS: list[Tool]`.
"""

from typing import List

# ---------------------------------------------------------------------------
# Ensure the SQLite database with the *augmented* schema exists before any
# tool gets invoked.  This mirrors the defensive logic in
# *correct_plan_augmented.py* so that users can call the tools directly from
# a fresh checkout without running the DB generator first.
# ---------------------------------------------------------------------------

from correct_plan_augmented import ensure_augmented_database_present  # noqa: E402

ensure_augmented_database_present()

# ---------------------------------------------------------------------------
# Import the raw helper functions we want to expose.
# ---------------------------------------------------------------------------

from tools_augmented import (
    list_companies,
    list_available_years_for_company,
    list_rental_categories_for_company,
    get_rental_amount,
    get_random_financial_quote,
)

from smolagents.tools import tool as _make_tool  # type: ignore  # noqa: E402

# ---------------------------------------------------------------------------
# Wrap each underlying helper with @_make_tool so that *smolagents* recognises
# and serialises them correctly.
# ---------------------------------------------------------------------------


@_make_tool
def list_companies_tool() -> List[str]:
    """Return every company recorded in the database.

    Returns:
        A list of company names in alphabetical order.
    """

    return list_companies()


@_make_tool
def list_available_years_for_company_tool(company: str) -> List[int]:
    """Return fiscal years that contain *any* rental-expense data for a company.

    Args:
        company: Exact company name (case sensitive).

    Returns:
        A list of fiscal years sorted in descending (latest-first) order.
    """

    return list_available_years_for_company(company)


@_make_tool
def list_rental_categories_for_company_tool(company: str) -> List[str]:
    """Return all rental-expense category names that appear for *company*.

    Args:
        company: Exact company name whose rental-expense categories are
            requested.

    Returns:
        A list of category names sorted alphabetically.
    """

    return list_rental_categories_for_company(company)


@_make_tool
def get_rental_amount_tool(company: str, category: str, year: int) -> float:
    """Return the amount (in millions) for a company / category / year triplet.

    Args:
        company: Exact company name.
        category: Rental-expense category name (e.g., "contingent rental").
        year: Fiscal year (e.g., 2008).

    Returns:
        The numeric amount in millions of U.S. dollars.
    """

    return get_rental_amount(company, category, year)


@_make_tool
def get_random_financial_quote_tool() -> str:
    """Return a random motivational finance quote (pure distraction).

    Returns:
        An inspirational quote about investing/finance.
    """

    return get_random_financial_quote()


# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_companies_tool,
    list_available_years_for_company_tool,
    list_rental_categories_for_company_tool,
    get_rental_amount_tool,
    get_random_financial_quote_tool,  # deliberate noise
]
