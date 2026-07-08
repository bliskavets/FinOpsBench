import sqlite3
from typing import List, Union
from pathlib import Path

# Default location where the synthetic DB generator writes the file.
DEFAULT_DB_PATH = Path(__file__).parent / "synthetic_finance.db"

######################################################################
# Helper utilities (not exposed as tools – internal use only)
######################################################################

def _get_connection(db_path: Union[str, Path] = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Return a read-only SQLite connection to the synthetic finance DB."""
    # `uri=True` enables opening the database in read-only mode using URI syntax
    db_uri = f"file:{Path(db_path).absolute()}?mode=ro"
    return sqlite3.connect(db_uri, uri=True)

######################################################################
# ------------------------------ TOOLS ------------------------------ #
# Each function below is intended to be exposed to the language agent.
######################################################################

def get_net_revenue_millions(year: int, db_path: Union[str, Path] = DEFAULT_DB_PATH) -> float:
    """Return the net revenue (in millions of USD) recorded for a given fiscal `year`.

    The data are fetched from the `financial_net_revenue` table inside the
    synthetic SQLite database generated in the previous step.
    """
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT net_revenue_millions FROM financial_net_revenue WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No net-revenue data available for year {year}.")
        return float(row[0])

def list_available_financial_years(db_path: Union[str, Path] = DEFAULT_DB_PATH) -> List[int]:
    """Return a sorted list of fiscal years for which net-revenue data exist in the DB.

    This can help an agent discover what years are present before requesting
    specific figures.
    """
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM financial_net_revenue ORDER BY year;")
        return [int(r[0]) for r in cur.fetchall()]

def compute_absolute_percent_change(old_value: float, new_value: float) -> float:
    """Compute the absolute percentage change from `old_value` to `new_value`.

    The formula is |new − old| / old × 100.  The returned figure is rounded to
    a single decimal place to match common financial-reporting conventions.
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from a baseline of 0.")
    pct = abs((new_value - old_value) / old_value * 100)
    return round(pct, 1)
