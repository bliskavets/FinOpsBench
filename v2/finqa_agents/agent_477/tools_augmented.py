import sqlite3
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

"""
Augmented toolset exposing higher-level, *task-specific* helpers that sit on
 top of the underlying SQLite database.  Direct SQL access is not exposed to
 the agent – every helper performs a narrowly-scoped query.

All tools raise ValueError on logically impossible / missing data so that an
agent can detect misuse.
"""

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not meant to be used by an agent directly)
# ---------------------------------------------------------------------------

def _query_one(query: str, params: tuple = ()) -> Optional[Any]:
    """Run SELECT that is expected to return a single row / single column."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None


def _query_all(query: str, params: tuple = ()) -> List[tuple]:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()


# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def lookup_company_id(company_name: str) -> int:
    """Return the internal id for a given company name (case-insensitive)."""
    res = _query_one(
        "SELECT id FROM companies WHERE LOWER(name)=LOWER(?)", (company_name,)
    )
    if res is None:
        raise ValueError(f"Company '{company_name}' not found in database")
    return int(res)


def list_buyback_programs(company_id: int) -> List[Dict[str, Any]]:
    """List all share-repurchase programmes for the company.

    Returns a list of dicts with keys: program_id, program_name, start_date,
    end_date, authorised_shares.
    """
    rows = _query_all(
        """
        SELECT id, program_name, start_date, end_date, authorized_shares
        FROM buyback_programs
        WHERE company_id = ?
        ORDER BY start_date
        """,
        (company_id,),
    )
    out = []
    for rid, name, s, e, auth in rows:
        out.append(
            {
                "program_id": int(rid),
                "program_name": name,
                "start_date": s,
                "end_date": e,
                "authorised_shares": int(auth),
            }
        )
    if not out:
        raise ValueError(f"No buyback programmes for company_id={company_id}")
    return out


def get_yearly_shares_repurchased(company_id: int, year: int) -> int:
    """Return the total number of shares repurchased by the company in *year*.

    Uses the financial_summary table (metric 'total_shares_repurchased')."""
    value = _query_one(
        """
        SELECT metric_value FROM financial_summary
         WHERE company_id=? AND year=? AND metric_name='total_shares_repurchased'
        """,
        (company_id, year),
    )
    if value is None:
        raise ValueError(
            f"No yearly repurchase summary for company_id={company_id}, year={year}"
        )
    return int(value)


def get_monthly_shares_for_program(
    program_id: int, year: int, month_abbrev: str
) -> int:
    """Aggregate total shares repurchased in a particular month for a programme.

    month_abbrev must be three-letter English abbreviation with initial capital
    (e.g. 'Oct').  Aggregation happens over the repurchase_batches table.
    """
    try:
        # Map month abbreviation -> month number for date arithmetic
        month_num = datetime.strptime(month_abbrev, "%b").month
    except ValueError:
        raise ValueError("month_abbrev must be standard three-letter abbrev (e.g. 'Nov')")

    start_date = f"{year:04d}-{month_num:02d}-01"
    end_day = 31  # SQLite date compare is lexicographic on ISO strings, fine here
    end_date = f"{year:04d}-{month_num:02d}-{end_day:02d}"

    value = _query_one(
        """
        SELECT SUM(shares) FROM repurchase_batches
         WHERE program_id=? AND batch_date BETWEEN ? AND ?
        """,
        (program_id, start_date, end_date),
    )
    if value is None:
        raise ValueError("No repurchase activity found for supplied arguments")
    return int(value)


def get_authorised_shares(program_id: int) -> int:
    """Return the maximum number of shares authorised for repurchase in the programme."""
    val = _query_one(
        "SELECT authorized_shares FROM buyback_programs WHERE id=?", (program_id,)
    )
    if val is None:
        raise ValueError(f"Programme id {program_id} not found")
    return int(val)


def list_q4_months() -> List[str]:
    """Return canonical list of month abbreviations that constitute Q4."""
    return ["Oct", "Nov", "Dec"]
