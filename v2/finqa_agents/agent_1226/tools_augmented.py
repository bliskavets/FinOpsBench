import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator_augmented.py

# ---------------------------------------------------------------------------
# Internal helpers (not exported)
# ---------------------------------------------------------------------------

def _connect(db_path: str = DB_PATH):
    """Return a read-only SQLite connection (auto-closes on GC)."""
    # `uri=True` allows us to open the DB in read-only mode which protects the
    # dataset from accidental writes by an agent.
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)


def _fetchone(query: str, params: tuple, db_path: str = DB_PATH):
    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()


def _fetchall(query: str, params: tuple = (), db_path: str = DB_PATH):
    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
#   Public tool functions – these constitute the agent’s toolbox
# ---------------------------------------------------------------------------

def list_companies(db_path: str = DB_PATH) -> List[str]:
    """Return a list with the names of all companies available in the database."""
    rows = _fetchall("SELECT name FROM company ORDER BY name", (), db_path)
    return [r[0] for r in rows]


def list_warranty_metric_names(company_name: str, db_path: str = DB_PATH) -> List[str]:
    """For *company_name*, return the names of every metric that is classified
    as a *warranty* metric (ordered alphabetically).
    """
    rows = _fetchall(
        """
        SELECT m.name
          FROM metric AS m
          JOIN company AS c ON c.id = m.company_id
         WHERE c.name = ? AND m.category = 'warranty'
         ORDER BY m.name
        """,
        (company_name,),
        db_path,
    )
    return [r[0] for r in rows]


def get_metric_amount(company_name: str, metric_name: str, year: int, db_path: str = DB_PATH) -> float:
    """Return the *amount* for the given (*company_name*, *metric_name*, *year*).

    Example usage:
        >>> get_metric_amount("Masco Corporation", "accruals_for_warranties_issued", 2012)
        42.0
    """
    row = _fetchone(
        """
        SELECT yf.amount
          FROM yearly_financial AS yf
          JOIN metric  AS m ON yf.metric_id = m.id
          JOIN company AS c ON m.company_id = c.id
         WHERE c.name = ? AND m.name = ? AND yf.year = ?
        """,
        (company_name, metric_name, year),
        db_path,
    )
    if row is None:
        raise ValueError(
            f"No amount found for company '{company_name}', metric '{metric_name}', year {year}."
        )
    return float(row[0])


# ---------------------------------------------------------------------------
#   Generic numerical helpers (carry-over from the base environment)
# ---------------------------------------------------------------------------

def calculate_percent_change(new_value: float, old_value: float) -> float:
    """Compute the percent change from *old_value* to *new_value* (numeric)."""
    if old_value == 0:
        raise ZeroDivisionError("old_value must be non-zero when computing percent change.")
    return (new_value - old_value) / old_value * 100.0


def format_percentage(value: float, decimals: int = 1) -> str:
    """Convert *value* into a human-readable percent string (e.g. "50%", "12.5%")."""
    if abs(value - round(value)) < 1e-9:
        return f"{int(round(value))}%"
    return f"{round(value, decimals)}%"


__all__ = [
    # exploration helpers
    "list_companies",
    "list_warranty_metric_names",
    # value retrieval
    "get_metric_amount",
    # math / formatting
    "calculate_percent_change",
    "format_percentage",
]