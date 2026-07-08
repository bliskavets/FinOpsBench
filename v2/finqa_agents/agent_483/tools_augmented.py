import os
import sqlite3
from typing import Optional, List, Dict

# -----------------------------------------------------------------------------
#                           Internal DB-connection helpers
# -----------------------------------------------------------------------------

DEFAULT_DB_PATH = os.path.join(os.path.dirname(__file__), "synthetic_finance.db")


def _get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Open a read-only* connection to the augmented synthetic finance DB.

    The helper raises FileNotFoundError if the database has not yet been
    generated.  A caller needn’t worry about closing the connection because the
    tools themselves take care of it.
    """
    path = db_path or DEFAULT_DB_PATH
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Synthetic finance database not found at '{path}'. Did you run the augmented generator?"
        )
    return sqlite3.connect(path)


# -----------------------------------------------------------------------------
#                              Publicly-exposed tools
# -----------------------------------------------------------------------------

# NOTE:  Every tool has a docstring **because the agent framework surfaces the
#        docstring as the natural-language description of the tool.  Keep them
#        succinct yet informative.


def find_year_id(calendar_year: int, db_path: Optional[str] = None) -> int:
    """Look up the internal surrogate key (year_id) for the provided calendar
    year.  Raises ValueError if the year is absent from the DB."""
    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute("SELECT year_id FROM years WHERE calendar_year = ?;", (calendar_year,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No entry for calendar year {calendar_year} in the 'years' table.")
    return int(row[0])


def find_scenario_type_id(
    driver: str,
    magnitude_pct: int,
    direction: str,
    db_path: Optional[str] = None,
) -> int:
    """Return the scenario_type_id matching the driver (e.g. 'interest_rate'),
    magnitude percentage (e.g. 10) and direction (e.g. 'increase').
    Raises ValueError if no such combination exists."""
    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT scenario_type_id
        FROM scenario_types
        WHERE driver = ? AND magnitude_pct = ? AND direction = ?;""",
        (driver, magnitude_pct, direction),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"Scenario type not found for driver='{driver}', magnitude={magnitude_pct}, direction='{direction}'."
        )
    return int(row[0])


def fetch_impact_musd(
    year_id: int,
    scenario_type_id: int,
    db_path: Optional[str] = None,
) -> float:
    """Fetch the impact in millions of USD recorded in the interest_rate_impacts
    fact table for the given (year_id, scenario_type_id) pair."""
    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT impact_musd
        FROM interest_rate_impacts
        WHERE year_id = ? AND scenario_type_id = ?;""",
        (year_id, scenario_type_id),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No impact found for year_id={year_id}, scenario_type_id={scenario_type_id}.")
    return float(row[0])


def compute_ratio(numerator: float, denominator: float, precision: int = 1) -> float:
    """Compute `numerator / denominator` rounded to `precision` decimal places.
    ZeroDivisionError is raised if the denominator is 0."""
    if denominator == 0:
        raise ZeroDivisionError("Cannot divide by zero when computing ratio.")
    return round(numerator / denominator, precision)


# -----------------------------------------------------------------------------
#                               Exploratory helpers
# -----------------------------------------------------------------------------
# The following tools are *not* required by the canonical solution path but are
# surfaced to an agent to encourage exploration (and misdirection!)
# -----------------------------------------------------------------------------


def list_all_scenario_types(db_path: Optional[str] = None) -> List[Dict[str, str]]:
    """Return a list of dictionaries describing every scenario type available
    in the DB.  Each dict contains driver, magnitude_pct and direction keys."""
    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute("SELECT driver, magnitude_pct, direction FROM scenario_types;")
    rows = cur.fetchall()
    conn.close()
    return [
        {"driver": d, "magnitude_pct": m, "direction": dir_} for (d, m, dir_) in rows
    ]


def fetch_fx_impact_example(year: int, direction: str = "strengthen", db_path: Optional[str] = None) -> float:
    """Example noisy helper that returns a random FX-driver impact (irrelevant to
    the main task).  Exists solely as a decoy and to showcase additional DB
    structure."""
    year_id = find_year_id(year, db_path)
    scenario_type_id = find_scenario_type_id("fx", 10, direction, db_path)
    return fetch_impact_musd(year_id, scenario_type_id, db_path)
