import sqlite3
from typing import List, Dict, Optional

DB_PATH = "synthetic_finance.db"  # database produced by synthetic_db_generator_augmented.py

###############################################################################
# Internal helpers (NOT intended to be called directly by the agent)          #
###############################################################################

def _open_conn():
    """Open a read-only connection to the SQLite DB."""
    return sqlite3.connect(DB_PATH)


def _fetch_one(query: str, params: tuple) -> Optional[sqlite3.Row]:
    conn = _open_conn()
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


def _fetch_all(query: str, params: tuple = ()) -> List[sqlite3.Row]:
    conn = _open_conn()
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

###############################################################################
# Public tools exposed to an agent                                            #
###############################################################################

# --- Navigation helpers ------------------------------------------------------

def list_all_acquisitions() -> List[str]:
    """Return the names of all acquisitions contained in the database."""
    rows = _fetch_all("SELECT name FROM acquisitions ORDER BY id;", ())
    return [row[0] for row in rows]


def find_acquisitions_by_keyword(keyword: str) -> List[str]:
    """Search acquisition names/descriptions containing a keyword (case-insensitive)."""
    like = f"%{keyword.lower()}%"
    rows = _fetch_all(
        """
        SELECT name FROM acquisitions
        WHERE lower(name) LIKE ? OR lower(description) LIKE ?
        ORDER BY id;
        """,
        (like, like),
    )
    return [row[0] for row in rows]


def get_acquisition_id(acquisition_name: str) -> int:
    """Resolve an acquisition name to its internal numeric ID."""
    row = _fetch_one(
        "SELECT id FROM acquisitions WHERE lower(name) = ? LIMIT 1;",
        (acquisition_name.lower(),),
    )
    if row is None:
        raise ValueError(f"Acquisition '{acquisition_name}' not found.")
    return int(row[0])

# --- Metric retrieval --------------------------------------------------------

def get_metric_for_acquisition(acquisition_name: str, metric_name: str) -> float:
    """Retrieve a metric for a specific acquisition using the human-readable name.

    Example:
        >>> get_metric_for_acquisition("Mark Winkler Portfolio", "total assets acquired")
        867558.0
    """
    acquisition_id = get_acquisition_id(acquisition_name)
    row = _fetch_one(
        """
        SELECT metric_value FROM acquisition_metrics
        WHERE acquisition_id = ? AND lower(metric_name) = ?
        LIMIT 1;
        """,
        (acquisition_id, metric_name.lower()),
    )
    if row is None:
        raise ValueError(
            f"Metric '{metric_name}' not found for acquisition '{acquisition_name}'."
        )
    return float(row[0])

# --- Financial calculations --------------------------------------------------

def calculate_ratio(numerator: float, denominator: float) -> float:
    """Return (numerator / denominator * 100) with full precision."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when calculating a ratio.")
    return (numerator / denominator) * 100


def round_to_one_decimal(value: float) -> float:
    """Round a floating-point number to one decimal place."""
    return round(value, 1)

# --- Distractor (non-essential) tools ---------------------------------------

def get_market_indicator(indicator: str, year: int) -> float:
    """Return the value of a macro-economic indicator for a specific year.
    This tool is NOT required for answering the current financial question but
    is provided to mimic a realistic analysis environment.
    """
    row = _fetch_one(
        """
        SELECT value FROM market_indicators
        WHERE lower(indicator) = ? AND year = ?
        LIMIT 1;
        """,
        (indicator.lower(), year),
    )
    if row is None:
        raise ValueError("Indicator or year not found in market_indicators table.")
    return float(row[0])
