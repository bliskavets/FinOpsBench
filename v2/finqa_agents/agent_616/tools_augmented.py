"""Collection of higher-level helper functions ("tools") that an agent can call
against the augmented synthetic_finance.db database.  These tools deliberately
expose information in small, composable chunks so that answering the target
question requires multiple reasoning / aggregation steps.

Each public function below is considered a *tool* and therefore must:
  • Contain a precise docstring that describes what the tool returns.
  • Accept only JSON-serialisable arguments (str / int / float / bool / list).
  • Return JSON-serialisable values (str / float / list / dict).

Private helpers (prefixed with an underscore) are NOT available to the agent.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional, Dict

# ---------------------------------------------------------------------------
# Configuration – where the augmented DB lives relative to this file.
# ---------------------------------------------------------------------------
DEFAULT_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# INTERNAL UTILITIES  (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _connect(db_path: Optional[Path] = None):
    """Return a context-managed connection + cursor tuple."""
    db_path = db_path or DEFAULT_DB_PATH
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row  # name-based access
    return conn, conn.cursor()


def _query_all(query: str, params: Tuple = (), db_path: Optional[Path] = None):
    conn, cur = _connect(db_path)
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# PUBLIC TOOLS  (available for agent usage)
# ---------------------------------------------------------------------------

# NOTE:  We purposely break the retrieval of information into multiple atomic
# calls so that an agent must stitch them together.


def list_lease_categories() -> List[str]:
    """Return the list of category names used to classify operating leases.

    Example response:
        ["Office", "Equipment", "Vehicles"]
    """
    rows = _query_all("SELECT category_name FROM lease_categories ORDER BY category_id")
    return [row[0] for row in rows]


def get_commitment_amount_for_year_and_category(year: str, category_name: str) -> float:
    """Return the commitment amount (in millions) for a specific year and
    lease category.

    Parameters
    ----------
    year : str
        Either a 4-digit calendar year (e.g., "2017") or the literal string
        "thereafter".
    category_name : str
        One of the names returned by `list_lease_categories()`.
    """
    rows = _query_all(
        """
        SELECT amount
        FROM operating_lease_commitments_detail AS d
        JOIN lease_categories            AS c ON d.category_id = c.category_id
        WHERE d.year = ? AND c.category_name = ?
        """,
        (year, category_name),
    )
    if not rows:
        raise ValueError(f"No commitment data found for year={year!r}, category={category_name!r}")
    return float(rows[0][0])


def get_total_operating_lease_commitments() -> float:
    """Return the *overall* total of future minimum commitments (in millions)
    across every year & category.
    """
    rows = _query_all(
        "SELECT total_amount FROM operating_lease_commitment_summary WHERE summary_id = 'overall'"
    )
    if not rows:
        raise RuntimeError("Summary total not found in database.")
    return float(rows[0][0])

# ---------------------------------------------------------------------------
# DISTRACTOR / IRRELEVANT TOOLS  (Agents may waste calls on these.)
# ---------------------------------------------------------------------------


def list_debt_securities() -> List[Dict]:
    """Return a list with basic descriptors for each debt security on the books.
    This information is *not* necessary for the operating-lease question but
    provides plausible alternative paths an agent may explore.
    """
    rows = _query_all("SELECT security_id, description, coupon, maturity_year FROM debt_securities")
    return [dict(row) for row in rows]


def get_outstanding_amount_for_security(security_id: int) -> float:
    """Return the current outstanding principal (in millions) for a given security.
    Not needed for the lease commitments problem.
    """
    rows = _query_all(
        "SELECT outstanding_amount FROM debt_securities WHERE security_id = ?",
        (security_id,),
    )
    if not rows:
        raise ValueError(f"Unknown security_id: {security_id}")
    return float(rows[0][0])


# What we export as tools:
__all__ = [
    "list_lease_categories",
    "get_commitment_amount_for_year_and_category",
    "get_total_operating_lease_commitments",
    # Distractor tools
    "list_debt_securities",
    "get_outstanding_amount_for_security",
]
