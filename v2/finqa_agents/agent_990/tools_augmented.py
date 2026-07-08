import sqlite3
from typing import List, Dict, Tuple

"""
A richer set of tools that operate on the **augmented** synthetic database.
Each function exposes a narrowly-scoped capability that an agent can chain
in order to recover the numbers it needs.  A few extra / irrelevant helper
functions are also provided to increase the search space for the agent.

Important implementation notes
------------------------------
• All SQL is executed through the private helper `_query_db`, never exposed
  directly.
• The default path `synthetic_finance.db` is used – the same file that
  `synthetic_db_generator_augmented.py` creates.
• Returned numeric amounts are in *millions of USD* and are Python `int`s
  (signed).
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------- #
#                          internal helper                               #
# ---------------------------------------------------------------------- #

def _query_db(query: str, params: Tuple = ()):
    """Run a read-only SQL query and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------- #
#                        core / task-relevant tools                      #
# ---------------------------------------------------------------------- #

def get_company_id_by_name(company_name: str) -> int:
    """
    Translate the human-readable company name (e.g., "Goldman Sachs") into the
    internal `company_id` used by the database.  Raises ValueError if the name
    is not found.
    """
    rows = _query_db(
        "SELECT company_id FROM companies WHERE name = ?", (company_name,)
    )
    if not rows:
        raise ValueError(f"Company '{company_name}' not found")
    return rows[0][0]


def list_fvo_years_for_company(company_id: int) -> List[int]:
    """
    Return all fiscal years for which *any* FVO total is available for the
    specified company.  The years are sorted in ascending order.
    """
    rows = _query_db(
        "SELECT year FROM yearly_totals_fvo WHERE company_id = ? ORDER BY year ASC",
        (company_id,),
    )
    return [r[0] for r in rows]


def get_fvo_total(company_id: int, year: int) -> int:
    """
    Fetch the disclosed TOTAL gain/(loss) figure – measured at fair value under
    the fair-value-option – for a specific `company_id` and `year`.
    A negative value represents an overall loss; a positive value a gain.
    """
    rows = _query_db(
        """
        SELECT total_amount
        FROM yearly_totals_fvo
        WHERE company_id = ? AND year = ?
        """,
        (company_id, year),
    )
    if not rows:
        raise ValueError(
            f"No FVO total found for company_id={company_id} in year={year}"
        )
    return rows[0][0]

# ---------------------------------------------------------------------- #
#                         distractor / ancillary tools                   #
# ---------------------------------------------------------------------- #

def get_fvo_component_breakdown(company_id: int, year: int) -> List[Tuple[str, int]]:
    """
    Return the list of (line_item, amount) tuples that make up the FVO total for
    a given company & year.  Summing all returned amounts should equal the
    total from `get_fvo_total`.  Mainly intended as a *distractor* utility for
    the agent – it is not required to solve the headline question.
    """
    # Find the corresponding statement_id first
    stmt_rows = _query_db(
        """
        SELECT statement_id
        FROM statements
        WHERE company_id = ? AND year = ? AND statement_type = 'FVO_TOTAL'
        """,
        (company_id, year),
    )
    if not stmt_rows:
        return []
    stmt_id = stmt_rows[0][0]
    comp_rows = _query_db(
        "SELECT line_item, amount FROM fvo_components WHERE statement_id = ?",
        (stmt_id,),
    )
    return [(line, amt) for line, amt in comp_rows]


def list_companies() -> List[str]:
    """Return the canonical names of all companies present in the dataset."""
    rows = _query_db("SELECT name FROM companies ORDER BY name ASC")
    return [r[0] for r in rows]


def sample_misc_transaction_pnl(company_id: int, n: int = 5) -> List[float]:
    """
    Return `n` random P&L values from the `misc_transactions` table for the
    supplied company.  Purely a red-herring – unrelated to the FVO totals.
    """
    rows = _query_db(
        """
        SELECT pnl FROM misc_transactions
        WHERE company_id = ?
        ORDER BY RANDOM() LIMIT ?
        """,
        (company_id, n),
    )
    return [row[0] for row in rows]
