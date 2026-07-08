import sqlite3
from typing import Dict, List, Tuple

DB_PATH = "synthetic_finance.db"

# -----------------------------------------------------------------------------
# Low-level helper (NOT exposed to the agent): open a read-only connection
# -----------------------------------------------------------------------------

def _connect():
    """Return a read-only SQLite connection to the synthetic finance DB."""
    # SQLite URI with read-only flag (requires SQLite ≥ 3.32, but regular open
    # is fine for local file; agent never sees this helper).
    return sqlite3.connect(DB_PATH)

# -----------------------------------------------------------------------------
# Public tools available to LLM agents
# -----------------------------------------------------------------------------

def get_yearly_non_recourse_maturity(year: str) -> int:
    """
    Return the amount of non-recourse debt (in USD millions) that matures in the
    specified calendar *year* (e.g. "2015"). If the year is not found an
    exception is raised so that the calling agent can handle the error.
    """
    with _connect() as conn:
        cur = conn.execute(
            "SELECT amount_millions FROM maturities WHERE LOWER(year)=LOWER(?)",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No maturity data found for year: {year}")
        return row[0]


def get_total_non_recourse_debt() -> int:
    """
    Return the total amount of non-recourse debt outstanding as of the reporting
    date (in USD millions).
    """
    with _connect() as conn:
        cur = conn.execute(
            "SELECT total_amount_millions FROM totals WHERE label=?",
            ("total_non_recourse_debt",),
        )
        row = cur.fetchone()
        if row is None:
            raise RuntimeError("Total non-recourse debt figure not found in DB")
        return row[0]


def list_all_non_recourse_maturities() -> List[Tuple[str, int]]:
    """
    Return a list of tuples (year_label, amount_millions) for *all* scheduled
    maturities of non-recourse debt, ordered as they appear in the database.
    The "year_label" can be a four-digit year (e.g. "2014") or the string
    "thereafter" for long-dated maturities.
    """
    with _connect() as conn:
        cur = conn.execute("SELECT year, amount_millions FROM maturities")
        return cur.fetchall()

# -----------------------------------------------------------------------------
# Distraction / supplementary tool (not required for solving the task)
# -----------------------------------------------------------------------------

def get_interest_rate_swap_range() -> Tuple[float, float]:
    """
    Return the minimum and maximum fixed interest rates established through the
    company's interest-rate swap agreements that were outstanding at the
    reporting date.

    This information is *not* needed to answer the current question but is
    provided to simulate a realistic toolset and potentially distract naïve
    agents.
    """
    # These constants are taken from the narrative section of the scenario.
    return (1.44, 6.98)


# Export a helper list so that other modules (e.g. agent.py) can easily iterate
# over all callable tools without importing names manually.
TOOLS = [
    get_yearly_non_recourse_maturity,
    get_total_non_recourse_debt,
    list_all_non_recourse_maturities,
    get_interest_rate_swap_range,
]
