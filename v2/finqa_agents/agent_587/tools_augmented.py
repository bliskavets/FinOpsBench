import sqlite3
from pathlib import Path
from typing import List, Optional, Union

"""Augmented set of domain-specific tools.
These helpers provide *indirect* access to the augmented synthetic_finance.db
produced by synthetic_db_generator_augmented.py.  Every tool is a thin,
well-documented wrapper around a particular SQL query so that an LLM agent
must chain several of them together to derive the final answer.

IMPORTANT:  No tool returns the required answer directly; the agent must
combine at least two calls (fetch balance ➜ fetch liability ➜ subtract) to
arrive at the solution.
"""

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------
_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _get_conn() -> sqlite3.Connection:
    """Return a read-only connection to the local SQLite file."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found at {_DB_PATH}. Make sure the DB generator has already run."
        )
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Dimension helpers
# ---------------------------------------------------------------------------

def get_year_id(calendar_year: int) -> int:
    """Translate a calendar year (e.g. 2015) into its surrogate *year_id*.

    The augmented schema employs a dimensional model in which fact tables store
    foreign keys to *dim_year*.  Many downstream tools therefore need the
    *year_id* rather than the raw year value – forcing the agent to call this
    helper first.
    """
    with _get_conn() as conn:
        cur = conn.execute(
            "SELECT year_id FROM dim_year WHERE calendar_year = ?;", (calendar_year,)
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No entry found in dim_year for calendar year {calendar_year}.")
    return int(row[0])


# ---------------------------------------------------------------------------
# Uncertain-tax-position (UTR) balance tools
# ---------------------------------------------------------------------------

def list_available_balance_metrics(year_id: int) -> List[str]:
    """Return a list of all *metric* names recorded in fact_utr_balance for the given year_id."""
    with _get_conn() as conn:
        cur = conn.execute(
            "SELECT DISTINCT metric FROM fact_utr_balance WHERE year_id = ? ORDER BY metric;",
            (year_id,),
        )
        metrics = [row[0] for row in cur.fetchall()]
    return metrics


def get_balance_amount(year_id: int, metric: str) -> int:
    """Retrieve the integer amount (in millions) for a given UTR *metric* and *year_id*.

    Example metrics include:
      • balance_dec31
      • additions_current_year
      • settlements
    """
    with _get_conn() as conn:
        cur = conn.execute(
            """
            SELECT amount_mil
            FROM fact_utr_balance
            WHERE year_id = ? AND metric = ?;
            """,
            (year_id, metric),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"Metric '{metric}' not found for year_id {year_id} in fact_utr_balance."
        )
    return int(row[0])


# ---------------------------------------------------------------------------
# UTR liability disclosure tools
# ---------------------------------------------------------------------------

def list_liability_types(year_id: int) -> List[str]:
    """Enumerate the different liability_type values that exist for a given year_id."""
    with _get_conn() as conn:
        cur = conn.execute(
            "SELECT DISTINCT liability_type FROM fact_utr_liability WHERE year_id = ? ORDER BY liability_type;",
            (year_id,),
        )
        liab_types = [row[0] for row in cur.fetchall()]
    return liab_types


def get_liability_amount(year_id: int, liability_type: str) -> int:
    """Return the liability disclosure figure (in millions) for the specified *liability_type*.

    The narrative disclosure that impacts the effective tax rate is stored with
    liability_type = 'effective_tax_rate_impact'.  Another distracting record
    for the same year uses liability_type = 'total_liability'.
    """
    with _get_conn() as conn:
        cur = conn.execute(
            """
            SELECT amount_mil
            FROM fact_utr_liability
            WHERE year_id = ? AND liability_type = ?;
            """,
            (year_id, liability_type),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"Liability type '{liability_type}' not found for year_id {year_id}."
        )
    return int(row[0])


# ---------------------------------------------------------------------------
# Noise / distractor tools (not needed for final answer)
# ---------------------------------------------------------------------------

def get_share_repurchase_cost(calendar_year: int) -> Optional[float]:
    """Return the aggregate cost (in millions) of share repurchases for a given year, if any.
    This tool is unrelated to the uncertain-tax-position question but emulates
    real-world filings that bundle multiple financial topics together.
    """
    try:
        year_id = get_year_id(calendar_year)
    except ValueError:
        return None

    with _get_conn() as conn:
        cur = conn.execute(
            "SELECT cost_mil FROM fact_share_repurchase WHERE year_id = ?;", (year_id,)
        )
        row = cur.fetchone()
    return float(row[0]) if row else None


def get_random_noise_metric(year_id: int, metric: str) -> Optional[float]:
    """Fetch a random numeric value from fact_random_noise – serves zero analytical purpose."""
    with _get_conn() as conn:
        cur = conn.execute(
            """
            SELECT value_real
            FROM fact_random_noise
            WHERE year_id = ? AND noise_metric = ?
            LIMIT 1;
            """,
            (year_id, metric),
        )
        row = cur.fetchone()
    return float(row[0]) if row else None


# ---------------------------------------------------------------------------
# Convenience helper (may aid debugging but is NOT mandatory for agent)
# ---------------------------------------------------------------------------

def list_years_with_complete_utr_data() -> List[int]:
    """Return calendar years that possess *both* a balance_dec31 and an effective-tax-rate liability."""
    with _get_conn() as conn:
        cur = conn.execute(
            """
            SELECT dy.calendar_year
            FROM dim_year dy
            JOIN fact_utr_balance fb ON fb.year_id = dy.year_id AND fb.metric = 'balance_dec31'
            JOIN fact_utr_liability fl ON fl.year_id = dy.year_id AND fl.liability_type = 'effective_tax_rate_impact'
            ORDER BY dy.calendar_year;
            """,
        )
        return [row[0] for row in cur.fetchall()]
