import sqlite3
from pathlib import Path
from typing import List, Dict

"""
A richer toolset that exposes the augmented synthetic_finance.db through a set
of narrowly-scoped helper functions.  There is still **no raw SQL access** for
an agent – every query must go through one (or many) of the tools below.

The knowledge required to answer the target question is deliberately split
across several tools so that an agent has to perform multiple hops:
   1. Identify the correct company (Entergy Gulf States Reconstruction …).
   2. Discover that company’s bond issues and pick the *Series A* one.
   3. Retrieve the total face value of that issue (denominator).
   4. Retrieve the tranche(s) that mature in 2022 and sum their amounts
      (numerator).
   5. Compute the percentage on its own.

Misleading / distractor helpers are also present to increase task complexity.
"""

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _ro_conn(db_path: Path = DB_PATH) -> sqlite3.Connection:
    """Open *read-only* SQLite connection (URI mode)."""
    uri = f"file:{db_path.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)

# ---------------------------------------------------------------------------
# Core tools (needed to reach the answer)
# ---------------------------------------------------------------------------

def find_company_by_name(partial_name: str) -> List[Dict[str, str]]:
    """Return companies whose name ILIKE the *partial_name* fragment.

    Each element: {company_id: int, name: str}
    """
    pattern = f"%{partial_name.lower()}%"
    with _ro_conn() as conn:
        conn.create_function("ilike", 2, lambda s, p: p in s.lower())
        cur = conn.cursor()
        cur.execute(
            """
            SELECT company_id, name
            FROM companies
            WHERE ilike(name, ?)
            """,
            (partial_name.lower(),),
        )
        rows = cur.fetchall()
    return [{"company_id": r[0], "name": r[1]} for r in rows]


def list_bond_issues_for_company(company_id: int) -> List[Dict]:
    """All bond issues (series) for the given company."""
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT issue_id, series_name, issued_date, total_amount_thousand
            FROM bond_issues
            WHERE company_id = ?
            ORDER BY issued_date
            """,
            (company_id,),
        )
        rows = cur.fetchall()
    return [
        {
            "issue_id": r[0],
            "series_name": r[1],
            "issued_date": r[2],
            "total_amount_thousand": int(r[3]),
        }
        for r in rows
    ]


def get_issue_total_amount(issue_id: int) -> int:
    """Total face value (in thousands USD) for a specific bond issue."""
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT total_amount_thousand FROM bond_issues WHERE issue_id = ?",
            (issue_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Bond issue id {issue_id} not found.")
        return int(row[0])


def list_tranches_for_issue(issue_id: int) -> List[Dict]:
    """Return every tranche that belongs to *issue_id*."""
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT tranche_id, tranche_name, interest_rate, due_year, amount_thousand
            FROM tranches
            WHERE issue_id = ?
            ORDER BY tranche_id
            """,
            (issue_id,),
        )
        rows = cur.fetchall()
    return [
        {
            "tranche_id": r[0],
            "tranche_name": r[1],
            "interest_rate": float(r[2]),
            "due_year": int(r[3]),
            "amount_thousand": int(r[4]),
        }
        for r in rows
    ]


def filter_tranches_by_year(tranches: List[Dict], year: int) -> List[Dict]:
    """Utility helper that keeps only the tranches that mature in *year*."""
    return [t for t in tranches if t["due_year"] == year]

# ---------------------------------------------------------------------------
# Distractor / convenience tools (not necessary but may lure an agent)
# ---------------------------------------------------------------------------

def list_all_companies() -> List[str]:
    """Return the legal names of every company present in the database."""
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM companies ORDER BY name")
        return [r[0] for r in cur.fetchall()]


def list_issues_due_in_year(year: int) -> List[Dict]:
    """Return bond issues whose *any* tranche matures in the given year.
    Useful but mixes data from many companies, adding noise.
    """
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT bi.issue_id, c.name, bi.series_name, bi.total_amount_thousand
            FROM bond_issues bi
            JOIN companies c USING(company_id)
            JOIN tranches t USING(issue_id)
            WHERE t.due_year = ?
            """,
            (year,),
        )
        rows = cur.fetchall()
    return [
        {
            "issue_id": r[0],
            "company_name": r[1],
            "series_name": r[2],
            "total_amount_thousand": int(r[3]),
        }
        for r in rows
    ]

# ---------------------------------------------------------------------------
# Public names
# ---------------------------------------------------------------------------

__all__ = [
    # Core tools
    "find_company_by_name",
    "list_bond_issues_for_company",
    "get_issue_total_amount",
    "list_tranches_for_issue",
    "filter_tranches_by_year",
    # Distractors
    "list_all_companies",
    "list_issues_due_in_year",
]