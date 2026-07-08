import sqlite3
from pathlib import Path
from typing import List, Optional
import random

# ---------------------------------------------------------------------------
# Path resolution helpers
# ---------------------------------------------------------------------------
_THIS_DIR = Path(__file__).resolve().parent
DB_PATH = _THIS_DIR / "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Internal low-level helpers (NOT exposed to the language model)
# ---------------------------------------------------------------------------

def _get_ro_connection() -> sqlite3.Connection:
    """Return a *read-only* connection to the SQLite database."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Synthetic finance database not found at {DB_PATH}. Did you run the generator?"
        )
    # Open in read-only mode via URI. Safer so the agent cannot mutate anything.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Public tool functions (visible to the agent). Each one has a descriptive
# docstring explaining its purpose, inputs and outputs.
# ---------------------------------------------------------------------------

def lookup_company_id(company_name: str) -> Optional[int]:
    """Return the internal database identifier for the given company or index name.

    Parameters
    ----------
    company_name : str
        The *exact* textual name of the entity (case-sensitive).

    Returns
    -------
    int | None
        The integer primary-key id stored in the database, or *None* if the
        company / index is not found.
    """
    with _get_ro_connection() as conn:
        cur = conn.execute("SELECT id FROM companies WHERE name = ?", (company_name,))
        row = cur.fetchone()
        return int(row[0]) if row else None


def lookup_date_id(date_text: str) -> Optional[int]:
    """Translate a human-readable date string (e.g. "1/3/2009") into its
    internal database id.

    The function does *not* accept ISO-formatted dates; it must match exactly
    the original formatting used in the scenario.

    Parameters
    ----------
    date_text : str
        Date string such as "1/2/2010".

    Returns
    -------
    int | None
        Row id from the *dates* table or *None* if not found.
    """
    with _get_ro_connection() as conn:
        cur = conn.execute("SELECT id FROM dates WHERE date_text = ?", (date_text,))
        row = cur.fetchone()
        return int(row[0]) if row else None


def get_cumulative_value_by_ids(company_id: int, date_id: int) -> Optional[float]:
    """Low-level access to the cumulative return metric via raw surrogate keys.

    Parameters
    ----------
    company_id : int
        Primary-key id from *companies* table.
    date_id : int
        Primary-key id from *dates* table.

    Returns
    -------
    float | None
        The cumulative value (what $100 invested at baseline is worth) or None.
    """
    with _get_ro_connection() as conn:
        cur = conn.execute(
            """
            SELECT cumulative_value
            FROM cumulative_returns
            WHERE company_id = ? AND date_id = ?
            """,
            (company_id, date_id),
        )
        row = cur.fetchone()
        return float(row[0]) if row else None


def get_cumulative_value(company_name: str, date_text: str) -> Optional[float]:
    """Convenience wrapper that fetches the cumulative return value in one hop.

    It internally resolves the company and date identifiers and then calls the
    lower-level helper.
    """
    c_id = lookup_company_id(company_name)
    d_id = lookup_date_id(date_text)
    if c_id is None or d_id is None:
        return None
    return get_cumulative_value_by_ids(c_id, d_id)


def compute_growth_factor(start_cum: float, end_cum: float) -> float:
    """Return the multiplicative growth factor between two cumulative values.

    Example: start 100, end 155.99 -> 1.5599.
    """
    if start_cum == 0:
        raise ValueError("start_cum cannot be zero")
    return end_cum / start_cum


def compute_profit(initial_investment: float, growth_factor: float) -> float:
    """Given an initial dollar amount and a growth factor, compute the profit part.
    It returns *profit only* (final balance minus initial).
    """
    final_balance = initial_investment * growth_factor
    return final_balance - initial_investment


def round_to_nearest_thousand(value: float) -> int:
    """Round a numeric value to the nearest thousand and return it as *int*.

    Example: 559900 -> 560000.
    """
    return int(round(value / 1000) * 1000)

# ---------------------------------------------------------------------------
# Extra / noisy tools that *look* attractive but are irrelevant for this task.
# ---------------------------------------------------------------------------

def list_companies_with_outsized_growth(year: int, threshold_factor: float = 2.0) -> List[str]:
    """Return company or index names whose cumulative return exceeded the given
    *threshold_factor* (e.g. 2.0 means >200%) at any point during *year*.

    This is primarily a discovery helper and is *not* required to answer the
    current question, but it may appear useful to a generic agent exploring the
    dataset.
    """
    query = """
        SELECT DISTINCT c.name
        FROM cumulative_returns cr
        JOIN companies c   ON c.id = cr.company_id
        JOIN dates     d   ON d.id = cr.date_id
        WHERE d.year = ? AND cr.cumulative_value >= ? * 100.0
    """
    with _get_ro_connection() as conn:
        cur = conn.execute(query, (year, threshold_factor))
        return [row[0] for row in cur.fetchall()]


def get_random_finance_quote() -> str:
    """Return an inspirational (yet irrelevant) finance quote. Pure distraction."""
    quotes = [
        "An investment in knowledge pays the best interest. – Benjamin Franklin",
        "The individual investor should act consistently as an investor and not as a speculator. – Ben Graham",
        "Know what you own, and know why you own it. – Peter Lynch",
        "Wide diversification is only required when investors do not understand what they are doing. – Warren Buffett",
    ]
    return random.choice(quotes)
