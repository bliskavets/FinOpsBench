"""tools_augmented.py

A richer set of *abstractions* ("tools") built on top of the **augmented synthetic_finance.db** produced by
`synthetic_db_generator_augmented.py`.

The tools purposely expose *only* high-level operations – they hide any SQL details from the language-model
agent.  Several alternative paths exist for obtaining Celanese’s R&D numbers so that the agent has to plan
(which tables / hops to use) instead of following a single obvious route.

IMPORTANT:
  • Every tool contains a concise doc-string.  The agent framework will surface that doc-string as the tool’s
    description.
  • The DB path is assumed to be `synthetic_finance.db` in the current working directory.
  • All monetary figures are returned in **millions** of the local statement currency (USD for Celanese).
"""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Optional

DB_PATH = "synthetic_finance.db"

###############################################################################
# Internal helpers (NOT exposed to the agent – their names start with an underscore)
###############################################################################

def _fetch_all(query: str, params=()) -> List[sqlite3.Row]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetch_one(query: str, params=()) -> Optional[sqlite3.Row]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row

###############################################################################
# PUBLIC TOOLS – these are the only functions the LLM agent will see & can call
###############################################################################

# --- Discovery helpers -------------------------------------------------------

def list_companies() -> List[Dict[str, str]]:
    """Return a list of all companies present in the database.

    Each list element is a dict with keys: `company_id`, `ticker`, `company_name`.
    Useful as a first step when the agent needs a company identifier.
    """
    rows = _fetch_all("SELECT company_id, ticker, company_name FROM companies ORDER BY company_name;")
    return [dict(row) for row in rows]


def find_company_id(company_identifier: str) -> int:
    """Find and return the `company_id` given a ticker symbol **or** (case-insensitive) company name.

    Raises ValueError if no company matches the supplied identifier.
    """
    row = _fetch_one(
        """
        SELECT company_id
        FROM companies
        WHERE LOWER(ticker) = LOWER(?) OR LOWER(company_name) = LOWER(?)
        LIMIT 1;
        """,
        (company_identifier, company_identifier),
    )
    if row is None:
        raise ValueError("Company not found: %s" % company_identifier)
    return int(row["company_id"])


# --- Statement-level helpers --------------------------------------------------

def list_statement_years(company_id: int) -> List[int]:
    """Return all fiscal years for which the selected company has an annual statement."""
    rows = _fetch_all(
        "SELECT fiscal_year FROM annual_statements WHERE company_id = ? ORDER BY fiscal_year;",
        (company_id,),
    )
    return [int(r["fiscal_year"]) for r in rows]


def get_line_item_value(company_id: int, fiscal_year: int, line_label: str) -> float:
    """Return the numeric value (in millions) for the given *line_label* within the specified fiscal year.

    Example line labels: "Revenue", "Net Income", "Research and Development Expense", ...
    Raises ValueError if the line item cannot be found.
    """
    row = _fetch_one(
        """
        SELECT sli.value_million
        FROM statement_line_items AS sli
        JOIN annual_statements AS st ON st.statement_id = sli.statement_id
        WHERE st.company_id = ? AND st.fiscal_year = ? AND LOWER(sli.line_label) = LOWER(?)
        LIMIT 1;
        """,
        (company_id, fiscal_year, line_label),
    )
    if row is None:
        raise ValueError("Line item not found for the given parameters.")
    return float(row["value_million"])


# --- Quarterly detail (optional, more granular path) -------------------------

def sum_quarterly_amount(company_id: int, fiscal_year: int, line_label: str) -> float:
    """Sum the quarterly amounts for a specific *line_label* across all four quarters.

    Currently only "Research and Development Expense" is supported.  Provided mainly as an alternative
    (longer) path that the agent *may* choose to follow in order to confirm annual totals.
    """
    if line_label.lower() != "research and development expense":
        raise ValueError("Quarterly breakdown only available for R&D expense in this synthetic DB.")

    rows = _fetch_all(
        """
        SELECT amount_million
        FROM rd_quarterly_breakdown
        WHERE company_id = ? AND fiscal_year = ?;
        """,
        (company_id, fiscal_year),
    )
    if not rows:
        raise ValueError("No quarterly data for the given parameters.")
    return round(sum(r["amount_million"] for r in rows), 2)

# --- Generic arithmetic utility --------------------------------------------

def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Calculate the percentage change from *old_value* to *new_value*.

    Formula: (new − old) / old × 100
    A negative result denotes a decrease.
    """
    if old_value == 0:
        raise ValueError("Cannot compute percentage change from zero.")
    return (new_value - old_value) / old_value * 100.0
