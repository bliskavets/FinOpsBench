from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Expose the *business-logic* helpers from ``tools_augmented.py`` as
smolagents-compatible tools so that they can be consumed by
``agent_runner.py`` (or any other *smolagents* client).

Each wrapper is decorated with ``@_make_tool`` which registers the function
with HuggingFace *smolagents*.  The wrappers are purposely thin – they do
nothing more than forward the call to the underlying helper while providing
Google-style doc-strings and explicit type hints (both requirements for
smolagents’ automatic argument validation).
"""

# ---------------------------------------------------------------------------
# 🔧  Ensure the SQLite database exists so that the helpers can operate.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import create_db

_DB_PATH = "synthetic_finance.db"  # must stay in-sync with other modules
create_db(_DB_PATH)  # idempotent – safe to invoke on every import

# ---------------------------------------------------------------------------
# 📚  Import the *real* helper functions that talk to the DB
# ---------------------------------------------------------------------------
from typing import List, Tuple

from tools_augmented import (
    list_companies,
    search_company_by_keyword,
    list_obligations_for_company,
    get_obligation_total_for_company,
    get_total_contractual_payments_for_company,
    get_amount_by_period,
    get_random_company_obligation_totals,
)

from smolagents.tools import tool as _make_tool  # decorator alias

# ---------------------------------------------------------------------------
# 🛠️  smolagents tool wrappers
# ---------------------------------------------------------------------------


@_make_tool
def list_companies_tool() -> List[str]:
    """Return the names of **all** companies stored in the database.

    Returns:
        List[str]: Alphabetically sorted list of every company name present in
        the synthetic finance database.
    """

    return list_companies()


@_make_tool
def search_company_by_keyword_tool(keyword: str) -> List[str]:
    """Find company names that contain *keyword* (case-insensitive search).

    Args:
        keyword: Sub-string used to filter company names (case-insensitive).

    Returns:
        List[str]: Company names whose full text contains ``keyword``.
    """

    return search_company_by_keyword(keyword)


@_make_tool
def list_obligations_for_company_tool(company_name: str) -> List[str]:
    """List all obligation descriptions recorded for a company.

    Args:
        company_name: Exact company name as stored in the database.

    Returns:
        List[str]: Obligation descriptions associated with ``company_name``.
    """

    return list_obligations_for_company(company_name)


@_make_tool
def get_obligation_total_for_company_tool(company_name: str, obligation_name: str) -> int:
    """Return the *total* dollar amount for a single obligation.

    Args:
        company_name: Company whose obligation total we need.
        obligation_name: Text description of the obligation (e.g. "operating lease obligations").

    Returns:
        int: Amount (in **thousands of USD**) corresponding to the *total* row
        of that obligation.
    """

    return get_obligation_total_for_company(company_name, obligation_name)


@_make_tool
def get_total_contractual_payments_for_company_tool(company_name: str) -> int:
    """Return the grand total of contractual payment obligations for a company.

    Args:
        company_name: Exact company name.

    Returns:
        int: The company’s overall contractual payment obligations (thousands
        of USD).
    """

    return get_total_contractual_payments_for_company(company_name)


@_make_tool
def get_amount_by_period_tool(company_name: str, obligation_name: str, period_label: str) -> int:
    """Return the amount for a *specific period* of an obligation.

    Args:
        company_name: Company name as stored in the DB.
        obligation_name: Obligation description.
        period_label: One of the disclosure’s period labels (e.g. "less than 1 year").

    Returns:
        int: Dollar amount (in thousands) for the requested period.
    """

    return get_amount_by_period(company_name, obligation_name, period_label)


@_make_tool
def get_random_company_obligation_totals_tool(n: int = 3) -> List[Tuple[str, str, int]]:
    """Return *n* random (company, obligation, total) tuples.

    Args:
        n: Number of random tuples to return.

    Returns:
        List[Tuple[str, str, int]]: Random (company, obligation, amount)
        triples.  Primarily a *distractor* tool – not required for the target
        question but useful for exploration.
    """

    return get_random_company_obligation_totals(n)


# ---------------------------------------------------------------------------
# 📦  Aggregate the exposed tool functions in a list that agent_runner.py
#     expects to import.
# ---------------------------------------------------------------------------
TOOLS = [
    list_companies_tool,
    search_company_by_keyword_tool,
    list_obligations_for_company_tool,
    get_obligation_total_for_company_tool,
    get_total_contractual_payments_for_company_tool,
    get_amount_by_period_tool,
    get_random_company_obligation_totals_tool,
]
