import sqlite3
from typing import List, Dict, Optional

# Default location where ``synthetic_db_generator_augmented.py`` stores the DB
DB_PATH = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Low-level helpers (internal)
# ---------------------------------------------------------------------------

def _get_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    """Return a *read-only* SQLite connection (helper – not a public tool)."""
    # NOTE: Python’s sqlite3 module does not expose an explicit read-only flag.
    # We rely on the calling code to refrain from mutating the DB.
    return sqlite3.connect(db_path)


# ---------------------------------------------------------------------------
# TOOL 1
# ---------------------------------------------------------------------------

def list_metrics_in_category(category_name: str, db_path: str = DB_PATH) -> List[str]:
    """
    Return the list of *metric codes* that belong to the specified category.

    Parameters
    ----------
    category_name : str
        The textual name of the category (e.g. "intangibles_2014_net_components").
    db_path : str
        Path to the SQLite database file.  Defaults to the synthetic DB generated
        by ``synthetic_db_generator_augmented.py``.

    Returns
    -------
    List[str]
        Metric codes that are linked to the category.  The list is empty when
        the category exists but contains no metrics; an error is raised when the
        category itself does not exist.
    """
    conn = _get_connection(db_path)
    try:
        cur = conn.cursor()
        # Ensure the category exists (fail fast – helps catch typos).
        cur.execute("SELECT id FROM categories WHERE name = ?;", (category_name,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Category '{category_name}' does not exist in the database.")
        category_id = row[0]

        cur.execute(
            """
            SELECT metric_code
            FROM metrics_catalog
            WHERE category_id = ?
            ORDER BY metric_code ASC
            """,
            (category_id,),
        )
        return [r[0] for r in cur.fetchall()]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# TOOL 2
# ---------------------------------------------------------------------------

def get_metric_value_for_year(metric_code: str, year: int, db_path: str = DB_PATH) -> Optional[float]:
    """
    Fetch the numeric *value* recorded for a given metric code in a specific year.

    Parameters
    ----------
    metric_code : str
        Code that uniquely identifies the metric (e.g. "goodwill").
    year : int
        The fiscal year of interest (e.g. 2008).
    db_path : str
        Path to the SQLite database file.  Defaults to the synthetic DB.

    Returns
    -------
    Optional[float]
        The metric value or ``None`` when the pair (metric, year) is missing.
    """
    conn = _get_connection(db_path)
    try:
        cur = conn.cursor()
        # Resolve metric_id from the catalog first.
        cur.execute("SELECT id FROM metrics_catalog WHERE metric_code = ?;", (metric_code,))
        mrow = cur.fetchone()
        if mrow is None:
            raise ValueError(f"Metric code '{metric_code}' not found in catalog.")
        metric_id = mrow[0]

        cur.execute(
            """
            SELECT value
            FROM metric_yearly_values
            WHERE metric_id = ? AND year = ?
            """,
            (metric_id, year),
        )
        vrow = cur.fetchone()
        return vrow[0] if vrow else None
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# TOOL 3
# ---------------------------------------------------------------------------

def compute_sum(numbers: List[float]) -> float:
    """
    Compute the arithmetic *sum* of a list of numbers.  Provided as a separate
    tool so that an agent must explicitly aggregate partial information.

    Parameters
    ----------
    numbers : List[float]
        Sequence of numeric values (e.g. component amounts) to be added.

    Returns
    -------
    float
        The total sum (``0.0`` for an empty list).
    """
    return float(sum(numbers))


# ---------------------------------------------------------------------------
# TOOL 4
# ---------------------------------------------------------------------------

def compute_percent_change(old_value: float, new_value: float) -> float:
    """
    Calculate the *percentage* change between two numeric values.

    The result is expressed as a signed percentage – for example ``65`` means a
    65 % increase and ``-10`` means a 10 % decrease.

    Parameters
    ----------
    old_value : float
        Baseline value (denominator).
    new_value : float
        Subsequent value (numerator).

    Returns
    -------
    float
        Percentage change.
    """
    if old_value == 0:
        raise ValueError("Cannot compute percent change when old_value is zero.")
    return (new_value - old_value) / old_value * 100.0


# ---------------------------------------------------------------------------
# Additional (distractor) tool – not needed for the correct answer but exposed
# ---------------------------------------------------------------------------

def get_metric_description(metric_code: str, db_path: str = DB_PATH) -> Optional[str]:
    """
    Provide a free-form *description* for a given metric code.  Useful for an
    agent that wants to understand *what* a metric represents – yet in most
    cases the textual description alone is not enough to compute numeric
    answers, so this tool can act as a (harmless) distraction.
    """
    conn = _get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT description FROM metrics_catalog WHERE metric_code = ?;",
            (metric_code,),
        )
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()
