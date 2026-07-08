import sqlite3
from typing import List, Tuple

"""
Augmented toolset for interacting with the richer synthetic_finance.db produced by
`synthetic_db_generator_augmented.py`.

The goal is to expose **granular** utilities so that an agent must compose several
calls (multi-hop reasoning) to reach the final answer.  A handful of extra /
irrelevant helpers are also provided as distractions.
"""

DB_PATH: str = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helpers (IDs & look-ups)
# ---------------------------------------------------------------------------

def list_segments() -> List[str]:
    """Return the names of all company segments recorded in the DB."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT name FROM segments ORDER BY name;")
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def get_segment_id(segment_name: str) -> int:
    """Resolve a segment name (e.g. "Utility") to its internal numeric ID."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT id FROM segments WHERE name = ?;", (segment_name,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Unknown segment '{segment_name}'.")
    return int(row[0])


def list_accounts() -> List[str]:
    """Return every account name held in the reference table (noise included)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT name FROM accounts ORDER BY name;")
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def get_account_id(account_name: str) -> int:
    """Resolve an account name (e.g. "Other Income") to its numeric ID."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT id FROM accounts WHERE name = ?;", (account_name,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Unknown account '{account_name}'.")
    return int(row[0])

# ---------------------------------------------------------------------------
# Mid-level financial data retrieval
# ---------------------------------------------------------------------------

def get_segment_account_value(segment_id: int, account_id: int, year: int) -> float:
    """Fetch the `amount_million` for a segment/account/year triple.

    Parameters
    ----------
    segment_id : int
    account_id : int
    year       : int

    Returns
    -------
    float
        The recorded amount in millions of US dollars.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_million
        FROM segment_financials
        WHERE segment_id = ? AND account_id = ? AND year = ?;
        """,
        (segment_id, account_id, year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No data for segment_id={segment_id}, account_id={account_id}, year={year}."
        )
    return float(row[0])

# ---------------------------------------------------------------------------
# Generic mathematical helpers (same as in the minimal toolset)
# ---------------------------------------------------------------------------

def calculate_percentage_increase(old_value: float, new_value: float) -> float:
    """Compute ((new - old) / old) * 100."""
    if old_value == 0:
        raise ZeroDivisionError("Cannot divide by zero when computing percentage change.")
    return (new_value - old_value) / old_value * 100.0


def format_percentage(value: float, decimals: int = 1) -> str:
    """Round and append a percent sign (e.g. 40.5%)."""
    return f"{round(value, decimals)}%"

# ---------------------------------------------------------------------------
# Extra / irrelevant tooling (potential distractions)
# ---------------------------------------------------------------------------

def get_macroeconomic_indicator(indicator: str, year: int) -> float:
    """Retrieve values from `macroeconomic_indicators` table (not useful for the task)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value FROM macroeconomic_indicators
        WHERE indicator = ? AND year = ?;
        """,
        (indicator, year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Indicator '{indicator}' not found for year {year}.")
    return float(row[0])