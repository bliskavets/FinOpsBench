import os
import sqlite3
from typing import List, Optional, Tuple

# -----------------------------------------------------------------------------
# Location of the augmented synthetic database (the generator stores it here by
# default).  Individual tools will open the DB in read-only mode so that the
# agent cannot mutate it.
# -----------------------------------------------------------------------------
DEFAULT_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _open_conn(db_path: str = DEFAULT_DB_PATH):
    """Helper: open a *read-only* SQLite connection to the synthetic DB."""
    if not os.path.exists(db_path):
        raise FileNotFoundError(
            f"Synthetic finance database not found at '{db_path}'. "
            "Run the augmented generator first."
        )
    # immutable=1 forbids writes, mode=ro prevents accidental creation of a new DB
    return sqlite3.connect(f"file:{db_path}?mode=ro&immutable=1", uri=True)


# -----------------------------------------------------------------------------
#                               PUBLIC TOOLS
# -----------------------------------------------------------------------------
# Tools are intentionally granular so that a reasoning agent has to orchestrate
# multiple calls (multi-hop) to obtain the final answer.
# -----------------------------------------------------------------------------


def list_available_report_years() -> List[int]:
    """Return all calendar years for which *any* company-level segment summary
    is available.  The list is sorted ascending.
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT year FROM company_segment_summary ORDER BY year")
        return [row[0] for row in cur.fetchall()]


def list_company_segments(year: int) -> List[str]:
    """Return the list of segment names (e.g. 'regulated_businesses') that have a
    company-level summary row for the given *year*.
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT segment_name FROM company_segment_summary WHERE year = ? ORDER BY segment_name",
            (year,),
        )
        return [row[0] for row in cur.fetchall()]


def get_total_customers_for_segment(year: int, segment_name: str) -> int:
    """Return the *total* number of customers for the specified company *segment*
    (e.g. 'regulated_businesses') in the given *year*.
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT total_customers FROM company_segment_summary WHERE year = ? AND segment_name = ?",
            (year, segment_name),
        )
        row = cur.fetchone()
        if row is None or row[0] is None:
            raise ValueError(
                f"No customer data found for segment '{segment_name}' in year {year}."
            )
        return row[0]


def get_population_served_millions_for_segment(year: int, segment_name: str) -> float:
    """Return the *estimated population served* (in millions) for the specified
    company *segment* and *year*.
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT total_population_m FROM company_segment_summary WHERE year = ? AND segment_name = ?",
            (year, segment_name),
        )
        row = cur.fetchone()
        if row is None or row[0] is None:
            raise ValueError(
                f"No population data found for segment '{segment_name}' in year {year}."
            )
        return row[0]

# ---------------------------- OPTIONAL / DECOY TOOLS --------------------------
# The following tools are *not* necessary to compute the final answer but are
# exposed intentionally to increase the branching factor of the search space.
# -----------------------------------------------------------------------------


def list_states() -> List[str]:
    """Return the list of all state names present in the database."""
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT state_name FROM states ORDER BY state_name")
        return [row[0] for row in cur.fetchall()]


def get_state_level_customers(year: int, state_name: str) -> int:
    """Return the number of customers in a given *state* for the regulated
    business segment for the specified *year*.
    Note: this data is *state-level*, not company-level, and therefore must be
    aggregated to answer the main question – it is mainly offered as a decoy.
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT c.customers
            FROM regulated_state_metrics AS c
            JOIN states s ON s.state_id = c.state_id
            WHERE c.year = ? AND s.state_name = ?
            """,
            (year, state_name),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No state-level data for {state_name!r} in year {year}.")
        return row[0]


def get_segment_revenue_millions(year: int, segment_name: str) -> float:
    """Return operating revenue (in millions) for the given *segment* in *year*.
    This is *not* required to compute the penetration ratio but could distract
    an un-careful agent.
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT total_revenue_m FROM company_segment_summary WHERE year = ? AND segment_name = ?",
            (year, segment_name),
        )
        row = cur.fetchone()
        if row is None or row[0] is None:
            raise ValueError(
                f"No revenue data for segment '{segment_name}' in year {year}."
            )
        return row[0]
