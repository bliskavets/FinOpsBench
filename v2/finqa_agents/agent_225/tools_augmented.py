import os
import sqlite3
from typing import List, Optional

# ---------------------------------------------------------------------------
# Configuration – where is the **augmented** SQLite DB located by default?
# The evaluation harness (and the agent) may override via environment var.
# ---------------------------------------------------------------------------
_DEFAULT_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


# ---------------------------------------------------------------------------
# Low-level helpers (private – NOT exposed as tools)
# ---------------------------------------------------------------------------

def _get_conn(db_path: str = _DEFAULT_DB_PATH):
    """Open a read-only SQLite connection (URI mode) so that tools cannot
    accidentally mutate the database."""
    # Use URI so we can set the immutable flag – extra safety even though not
    # strictly required.
    uri = f"file:{db_path}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _fetch_single_value(metric_name: str, iso_date: str, db_path: str = _DEFAULT_DB_PATH) -> Optional[float]:
    """Return the *value* (in millions of USD) for a (metric_name, iso_date)
    pair or None if that combination does not exist in the DB."""
    conn = _get_conn(db_path)
    cur = conn.cursor()

    cur.execute(
        """
        SELECT mv.value
        FROM metrics AS m
        JOIN metric_values AS mv ON mv.metric_id = m.metric_id
        WHERE m.name = ? AND mv.metric_date = ?
        LIMIT 1;
        """,
        (metric_name, iso_date),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


# ---------------------------------------------------------------------------
# Public tool functions – these are what an agent will be allowed to call.
# The docstrings must be descriptive and *self-contained* so agents understand
# their purpose without reading code.
# ---------------------------------------------------------------------------


def list_available_metric_names(db_path: str = _DEFAULT_DB_PATH) -> List[str]:
    """Return a list of every metric name present in the tax database.  This is
    useful for exploration when you do not yet know which metrics exist."""
    conn = _get_conn(db_path)
    cur = conn.cursor()
    cur.execute("SELECT name FROM metrics ORDER BY name;")
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def get_metric_value(metric_name: str, iso_date: str, db_path: str = _DEFAULT_DB_PATH) -> float:
    """Generic retrieval: given a metric name (e.g. 'gross_utb_balance') and an
    ISO date (yyyy-mm-dd) return the numeric value stored in the database in
    *millions of USD*.  Raises ValueError when the pair does not exist."""
    val = _fetch_single_value(metric_name, iso_date, db_path)
    if val is None:
        raise ValueError(f"No entry for metric '{metric_name}' on date {iso_date}.")
    return val


# Convenience wrappers around the generic function – these mirror real world
# finance terminology and spare the agent from memorising exact metric names.

def get_interest_gross(iso_date: str, db_path: str = _DEFAULT_DB_PATH) -> float:
    """Return the *interest* component (in millions USD) of accrued interest &
    penalties for the given date (ISO format)."""
    return get_metric_value("interest_gross", iso_date, db_path)


def get_penalties_gross(iso_date: str, db_path: str = _DEFAULT_DB_PATH) -> float:
    """Return the *penalties* component (in millions USD) of accrued interest &
    penalties for the given date (ISO format)."""
    return get_metric_value("penalties_gross", iso_date, db_path)


def get_net_utb_effective_tax_rate(iso_date: str, db_path: str = _DEFAULT_DB_PATH) -> float:
    """Return the *net* Unrecognised Tax Benefits (UTB) amount that affects the
    effective tax rate for the specified date (millions USD)."""
    return get_metric_value("net_utb_effective_tax_rate", iso_date, db_path)


# ---------------------------------------------------------------------------
# Simple arithmetic helpers – exposed so the agent can chain numeric results.
# ---------------------------------------------------------------------------

def add_two_numbers(a: float, b: float) -> float:
    """Return the arithmetic sum of two numeric inputs.  Helpful when partial
    amounts (like interest and penalties) need to be combined."""
    return a + b


def calculate_percentage_truncate(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Compute (numerator / denominator × 100) and *truncate* (not round) the
    result to the requested number of decimal places.  Returns a string with a
    trailing percent sign, e.g. '19.4%'.  A ZeroDivisionError is raised when
    the denominator equals zero."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing a percentage.")

    factor = 10 ** decimals
    raw = numerator / denominator * 100.0
    truncated = int(raw * factor) / factor
    return f"{truncated:.{decimals}f}%"