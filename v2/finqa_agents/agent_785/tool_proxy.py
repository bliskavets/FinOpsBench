from __future__ import annotations

"""tool_proxy.py – Proxy layer that exposes database helper functions as
*smolagents* tools.

Three responsibilities:
1. Guarantee the augmented SQLite database exists and contains Apple data.
2. Wrap each low-level helper with the `@_make_tool` decorator so a
   *smolagents* agent can call them.
3. Publish the wrapped callables via a TOOLS list that `agent_runner.py`
   imports.
"""

from importlib import import_module
from pathlib import Path
import sys
from typing import List, Tuple, Dict, Optional

# ---------------------------------------------------------------------------
# 1️⃣  Make sure the augmented synthetic database is present                 #
# ---------------------------------------------------------------------------
_DB_PATH = "synthetic_finance.db"

def _ensure_augmented_db(db_path: str = _DB_PATH) -> None:
    """Create/refresh the augmented DB so it definitely contains Apple Inc.

    The function regenerates the database if **any** of the following holds:
    • The file does not yet exist.
    • The *companies* table is missing the "Apple Inc." row.
    • The file exists but is corrupt / incompatible with the expected schema.

    Args:
        db_path: Filesystem path where the SQLite database should live.
    """
    regenerate = not Path(db_path).exists()

    if not regenerate:
        import sqlite3
        try:
            with sqlite3.connect(db_path) as conn:
                cur = conn.cursor()
                cur.execute(
                    "SELECT 1 FROM companies WHERE lower(company_name)=lower(?) LIMIT 1;",
                    ("Apple Inc.",),
                )
                regenerate = cur.fetchone() is None
        except sqlite3.DatabaseError:
            regenerate = True  # corrupt / incompatible DB – safer to rebuild

    if regenerate:
        gen = import_module("synthetic_db_generator_augmented")
        original_argv = sys.argv
        try:
            # Simulate CLI call: synthetic_db_generator_augmented --output <db_path>
            sys.argv = ["synthetic_db_generator_augmented.py", "--output", db_path]
            gen.main()
        finally:
            sys.argv = original_argv

# Run the check *before* importing the tools that open the DB read-only.
_ensure_augmented_db()

# ---------------------------------------------------------------------------
# 2️⃣  Import low-level helpers and decorate them                           #
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id,
    list_company_fiscal_years,
    get_shareholder_return,
    get_first_and_last_years,
    # Distraction helpers
    get_dividend,
    list_stock_indices,
    get_index_return,
)

from smolagents.tools import tool as _make_tool


@_make_tool
def get_company_id_tool(company_name: str) -> Optional[int]:
    """Return the internal numeric identifier for *company_name*.

    Args:
        company_name: The (case-insensitive) name of the company, e.g.
            "Apple Inc.".

    Returns:
        The integer ``company_id`` stored in the database, or ``None`` if the
        company is not found.
    """
    return get_company_id(company_name)


@_make_tool
def list_company_fiscal_years_tool(company_id: int) -> List[int]:
    """List all fiscal years for which the company has shareholder-return data.

    Args:
        company_id: Integer identifier previously obtained via
            ``get_company_id_tool``.

    Returns:
        An **ascending** list of four-digit fiscal-year integers.
    """
    return list_company_fiscal_years(company_id)


@_make_tool
def get_shareholder_return_tool(company_id: int, fiscal_year: int) -> int:
    """Fetch the cumulative shareholder-return value for a company-year pair.

    Args:
        company_id: Numeric identifier of the company.
        fiscal_year: Four-digit fiscal year, e.g. ``2013``.

    Returns:
        The cumulative total shareholder return value (same units as stored in
        the database).
    """
    return get_shareholder_return(company_id, fiscal_year)


@_make_tool
def get_first_and_last_years_tool(company_id: int) -> Tuple[int, int]:
    """Return the earliest and latest fiscal years recorded for the company.

    Args:
        company_id: Numeric identifier of the company.

    Returns:
        A tuple ``(first_year, last_year)`` giving the minimum and maximum
        fiscal years available for *company_id*.
    """
    return get_first_and_last_years(company_id)

# ---------------------------------------------------------------------------
# Distraction / supplementary tools – not needed for the optimal solution   #
# ---------------------------------------------------------------------------

@_make_tool
def get_dividend_tool(company_name: str, fiscal_year: int) -> float:
    """Return the cash dividend per share (distractor function).

    Args:
        company_name: Company name (case-insensitive).
        fiscal_year: Four-digit fiscal year.

    Returns:
        Dividend per share expressed in USD.
    """
    return get_dividend(company_name, fiscal_year)


@_make_tool
def list_stock_indices_tool() -> List[str]:
    """Return the names of all stock indices present in the database.

    Args:
    Returns:
        A list of index names (strings) ordered alphabetically.
    """
    return list_stock_indices()


@_make_tool
def get_index_return_tool(index_name: str, fiscal_year: int) -> int:
    """Return the shareholder-return value for a stock index in a given year.

    Args:
        index_name: Name of the stock index (case-insensitive).
        fiscal_year: Four-digit fiscal year.

    Returns:
        The cumulative total shareholder return for the specified index and
        year.
    """
    return get_index_return(index_name, fiscal_year)

# ---------------------------------------------------------------------------
# 3️⃣  Export the list expected by agent_runner.py                           #
# ---------------------------------------------------------------------------
TOOLS = [
    # Core tools necessary for the best reasoning path
    get_company_id_tool,
    list_company_fiscal_years_tool,
    get_shareholder_return_tool,
    get_first_and_last_years_tool,
    # Additional / distraction tools
    get_dividend_tool,
    list_stock_indices_tool,
    get_index_return_tool,
]
