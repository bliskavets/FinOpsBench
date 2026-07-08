import sqlite3
from functools import lru_cache
from typing import List, Tuple, Optional

"""
Expanded toolset that works against the **augmented** synthetic_finance.db
created by `synthetic_db_generator_augmented.py`.

Design goals
------------
1.  Enforce multi-hop reasoning.  No single call directly returns the final
    number required to answer the question.
2.  Stay human-readable – each tool’s name and docstring clearly communicates
    its behaviour so that an LLM can chain them together.
3.  Provide *several* potentially useful (and a few irrelevant) abstractions
    so that naïve agents can be distracted, while still leaving a clean path
    for a disciplined solver.

Key relational patterns the agent will have to discover:
• Map company *name* ➜ internal numeric `company_id`.
• Pull all obligation *categories* for the target year.
• Sum each category’s amount to reconstruct the 2019 total (1,023).
• Retrieve both the *total* and the *funded* private-equity commitments and
  compute their difference (120 – 78 = 42).
"""

DB_PATH = "synthetic_finance.db"

###########################################################################
#                               Helpers                                   #
###########################################################################

def _connect():
    """Return a new SQLite connection (auto-closing via *with* is recommended)."""
    conn = sqlite3.connect(DB_PATH)
    # Make returned rows behave like dictionaries (optional convenience).
    conn.row_factory = sqlite3.Row
    return conn


@lru_cache(maxsize=None)
def _company_id_from_name(company_name: str) -> Optional[int]:
    """Translate a human company name to its internal `company_id`.  Cached."""
    with _connect() as conn:
        cur = conn.execute(
            """SELECT id FROM companies WHERE lower(name) = lower(?) LIMIT 1;""",
            (company_name.strip(),),
        )
        row = cur.fetchone()
        return row["id"] if row else None

###########################################################################
#                                  Tools                                  #
###########################################################################

# 1. Basic catalogue tools ------------------------------------------------

def list_companies() -> List[str]:
    """Return an alphabetically-sorted list of all company names in the DB."""
    with _connect() as conn:
        rows = conn.execute("SELECT name FROM companies ORDER BY name ASC;").fetchall()
    return [row["name"] for row in rows]


def get_company_id(company_name: str) -> Optional[int]:
    """Return the integer `company_id` for the specified company name."""
    return _company_id_from_name(company_name)

# 2. Contractual obligations ---------------------------------------------

def list_obligation_categories(company_name: str, year: int) -> List[str]:
    """List all contractual-obligation categories that a company reports for a
    given year.  Example categories: "operating_leases", "data_acquisition", …

    The list is returned in alphabetical order for determinism.
    """
    comp_id = _company_id_from_name(company_name)
    if comp_id is None:
        return []
    with _connect() as conn:
        rows = conn.execute(
            """SELECT DISTINCT category FROM obligations
                 WHERE company_id = ? AND year = ?
                 ORDER BY category ASC;""",
            (comp_id, year),
        ).fetchall()
    return [row["category"] for row in rows]


def get_obligation_amount(company_name: str, category: str, year: int) -> Optional[int]:
    """Return the amount (in millions) for a single category / year / company.
    Returns `None` if the triplet is not found.
    """
    comp_id = _company_id_from_name(company_name)
    if comp_id is None:
        return None
    with _connect() as conn:
        row = conn.execute(
            """SELECT amount FROM obligations
                 WHERE company_id = ? AND lower(category) = lower(?) AND year = ?
                 LIMIT 1;""",
            (comp_id, category, year),
        ).fetchone()
    return row["amount"] if row else None

# Convenience summary tool that *could* mislead an agent if mis-used.

def get_total_obligations_for_year(company_name: str, year: int) -> Optional[int]:
    """Return the *sum* of all obligation categories for a company in a year.
    This duplicates work that an agent might otherwise do manually but is
    provided mainly to expand the tool set.  A disciplined agent might still
    prefer the granular tools above.
    """
    comp_id = _company_id_from_name(company_name)
    if comp_id is None:
        return None
    with _connect() as conn:
        row = conn.execute(
            """SELECT SUM(amount) AS total FROM obligations
                 WHERE company_id = ? AND year = ?;""",
            (comp_id, year),
        ).fetchone()
    return row["total"] if row and row["total"] is not None else None

# 3. Private-equity commitment details ------------------------------------

def get_total_pe_commitment(company_name: str) -> Optional[int]:
    """Return the authorised *total* commitment size (in millions)."""
    comp_id = _company_id_from_name(company_name)
    if comp_id is None:
        return None
    with _connect() as conn:
        row = conn.execute(
            "SELECT total_commitment FROM pe_commitments WHERE company_id = ?;",
            (comp_id,),
        ).fetchone()
    return row["total_commitment"] if row else None


def get_funded_pe_commitment(company_name: str) -> Optional[int]:
    """Return the amount that has already been funded (in millions)."""
    comp_id = _company_id_from_name(company_name)
    if comp_id is None:
        return None
    with _connect() as conn:
        row = conn.execute(
            "SELECT funded_to_date FROM pe_commitments WHERE company_id = ?;",
            (comp_id,),
        ).fetchone()
    return row["funded_to_date"] if row else None

# Additional (possibly misleading) helper ---------------------------------

def get_pe_commitment_schedule(company_name: str) -> List[Tuple[int, int]]:
    """Return a list of `(planned_year, planned_amount)` tuples that show the
    management’s projected cash calls for the PE commitment.  This information
    is *not* required to compute the remaining commitment but may distract a
    shallow agent.
    """
    comp_id = _company_id_from_name(company_name)
    if comp_id is None:
        return []
    with _connect() as conn:
        rows = conn.execute(
            """SELECT planned_year, planned_amt FROM pe_commitment_schedule
                 WHERE company_id = ? ORDER BY planned_year ASC;""",
            (comp_id,),
        ).fetchall()
    return [(row["planned_year"], row["planned_amt"]) for row in rows]
