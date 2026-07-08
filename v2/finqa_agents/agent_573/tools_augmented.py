import sqlite3
import os
from typing import Optional, List, Dict, Tuple, Any

"""
A richer (and intentionally more distracting) toolset for interacting with the
augmented synthetic finance database generated in
`synthetic_db_generator_augmented.py`.

Key design goals:
1.  Preserve a multi-hop path to the information required to answer the target
    question (13.4 %).  In the augmented schema, that path is:

       a.  map segment name  ➜  segment_id  (segments)
       b.  look up NII value for (year, segment_id, basis='managed')

2.  Expose *multiple* overlapping utilities so that an agent must decide which
    tools matter.  Several tools return irrelevant or incomplete data to add
    complexity.
"""

# ---------------------------------------------------------------------------
# Configuration / helpers
# ---------------------------------------------------------------------------

DB_PATH = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _ensure_db() -> sqlite3.Connection:
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' not found. Ensure the synthetic DB is generated first."
        )
    return sqlite3.connect(DB_PATH)


def _query_one(query: str, params: Tuple[Any, ...]) -> Optional[Any]:
    """Run *query* with *params* and return the first column of the first row (or None)."""
    conn = _ensure_db()
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def _query_all(query: str, params: Tuple[Any, ...]) -> List[Tuple[Any, ...]]:
    conn = _ensure_db()
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Core tools (directly or indirectly useful for the answer)
# ---------------------------------------------------------------------------

def list_segments() -> List[str]:
    """Return a list of all business-segment names stored in the DB."""
    rows = _query_all("SELECT name FROM segments ORDER BY id;", ())
    return [r[0] for r in rows]


def get_segment_id(segment_name: str) -> int:
    """Translate a human-readable *segment_name* to its numeric identifier."""
    seg_id = _query_one("SELECT id FROM segments WHERE name = ?;", (segment_name,))
    if seg_id is None:
        raise ValueError(f"Unknown segment name: {segment_name}")
    return seg_id


def get_net_interest_income_managed(year: int, segment_name: str) -> float:
    """Return Net Interest Income (managed basis) for *segment_name* in *year* (USD millions)."""
    seg_id = get_segment_id(segment_name)
    value = _query_one(
        """
        SELECT value FROM net_interest_income
         WHERE year = ? AND segment_id = ? AND basis = 'managed';
        """,
        (year, seg_id),
    )
    if value is None:
        raise ValueError(
            f"Managed-basis NII not found for segment '{segment_name}' in {year}."
        )
    return value


def get_net_interest_income_reported(year: int, segment_name: str) -> float:
    """Return Net Interest Income (reported basis). Mostly a distraction for the agent."""
    seg_id = get_segment_id(segment_name)
    value = _query_one(
        """
        SELECT value FROM net_interest_income
         WHERE year = ? AND segment_id = ? AND basis = 'reported';
        """,
        (year, seg_id),
    )
    if value is None:
        raise ValueError(
            f"Reported-basis NII not found for segment '{segment_name}' in {year}."
        )
    return value

# ---------------------------------------------------------------------------
# Auxiliary / distracting tools
# ---------------------------------------------------------------------------

def get_average_interest_earning_assets(year: int, segment_name: str) -> float:
    """Return average interest-earning assets (USD millions) — not needed for the task."""
    seg_id = get_segment_id(segment_name)
    value = _query_one(
        "SELECT value FROM average_interest_earning_assets WHERE year = ? AND segment_id = ?;",
        (year, seg_id),
    )
    if value is None:
        raise ValueError(
            f"Average assets not found for segment '{segment_name}' in {year}."
        )
    return value


def get_exchange_rate(currency: str) -> float:
    """Return the USD exchange rate for the given ISO currency code (pure noise)."""
    rate = _query_one("SELECT usd_rate FROM exchange_rates WHERE currency = ?;", (currency.upper(),))
    if rate is None:
        raise ValueError(f"Unknown currency code '{currency}'.")
    return rate


def get_headlines(year: int) -> List[str]:
    """Return the list of stored corporate headlines for *year* (irrelevant to the maths)."""
    rows = _query_all("SELECT headline FROM headlines WHERE year = ?;", (year,))
    return [r[0] for r in rows]

# Convenience wrapper that an agent *could* call instead of piecing via segment-id
# route.  Leaving this here but note that it is purposely **less discoverable**
# (name not obviously linked to the required concept).

def firmwide_managed_nii(year: int) -> float:
    """Return firm-wide net interest income (managed). Wrapper around the generic getter."""
    return get_net_interest_income_managed(year, "Firmwide")


# The counterpart for CIB Markets — again adding a layer of naming ambiguity.

def cib_markets_managed_nii(year: int) -> float:
    """Return managed-basis NII for the CIB Markets business line."""
    return get_net_interest_income_managed(year, "CIB Markets")
