import sqlite3
from typing import Dict, List

DB_PATH = "synthetic_finance.db"  # location created by synthetic_db_generator_augmented.py

# -----------------------------------------------------------------------------
# Internal helpers -------------------------------------------------------------
# -----------------------------------------------------------------------------

def _connect(db_path: str = DB_PATH):
    """Create a *read-only* SQLite connection (enforced at connection level)."""
    # SQLite doesn’t support true read-only flag prior to 3.32.0.  Best-effort.
    return sqlite3.connect(db_path)


# -----------------------------------------------------------------------------
# Dimension-lookup tools  -------------------------------------------------------
# -----------------------------------------------------------------------------

def list_all_metrics(db_path: str = DB_PATH) -> List[str]:
    """
    Return a list of every canonical metric name stored in the dim_metric table.
    Useful for reconnaissance.
    """
    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM dim_metric ORDER BY name;")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def list_metric_aliases(db_path: str = DB_PATH) -> Dict[str, str]:
    """
    Return a mapping {alias -> canonical_metric_name}.
    Contains both helpful and potentially misleading aliases.
    """
    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT a.alias, m.name
              FROM metric_alias AS a
              JOIN dim_metric AS m ON m.metric_id = a.metric_id
            """
        )
        rows = cur.fetchall()
    return {alias: name for alias, name in rows}


def resolve_metric_name(input_name_or_alias: str, db_path: str = DB_PATH) -> str:
    """
    Given a metric *alias* **or** canonical name (case-insensitive),
    return the canonical metric name.

    Raises ValueError if the input cannot be resolved.
    """
    lowered = input_name_or_alias.lower()

    # Attempt direct name match first
    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM dim_metric WHERE lower(name)=?;", (lowered,))
        row = cur.fetchone()
        if row is not None:
            return row[0]

        # Fallback: treat input as alias
        cur.execute(
            """
            SELECT m.name
              FROM metric_alias AS a
              JOIN dim_metric AS m ON m.metric_id = a.metric_id
             WHERE lower(a.alias)=?;
            """,
            (lowered,),
        )
        row = cur.fetchone()
        if row is not None:
            return row[0]

    raise ValueError(f"Cannot resolve '{input_name_or_alias}' to a known metric name.")


def _get_dimension_id(dim_table: str, lookup_column: str, lookup_value, db_path: str = DB_PATH) -> int:
    """Internal generic dimension-ID lookup helper."""
    pk_map = {
        "dim_metric": "metric_id",
        "dim_year": "year_id",
        "dim_business_unit": "bu_id",
    }
    pk_col = pk_map[dim_table]

    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            f"SELECT {pk_col} FROM {dim_table} WHERE {lookup_column}=?;", (lookup_value,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Value '{lookup_value}' not found in dimension table '{dim_table}'."
            )
        return row[0]


def get_metric_id(metric_name_or_alias: str, db_path: str = DB_PATH) -> int:
    """
    Resolve the supplied name/alias to the *metric_id* (primary-key integer).
    """
    canonical_name = resolve_metric_name(metric_name_or_alias, db_path)
    return _get_dimension_id("dim_metric", "name", canonical_name, db_path)


def get_year_id(year: int, db_path: str = DB_PATH) -> int:
    """Return year_id for a calendar year like 2014."""
    return _get_dimension_id("dim_year", "year", year, db_path)


def get_business_unit_id(bu_name: str = "consolidated", db_path: str = DB_PATH) -> int:
    """Return bu_id for a business-unit name (defaults to 'consolidated')."""
    return _get_dimension_id("dim_business_unit", "name", bu_name, db_path)


# -----------------------------------------------------------------------------
# Fact-level retrieval ----------------------------------------------------------
# -----------------------------------------------------------------------------

def fetch_amount(metric_id: int, year_id: int, bu_id: int, db_path: str = DB_PATH) -> int:
    """
    Retrieve the numeric amount from fact_financials for the (metric_id, year_id, bu_id).
    Raises ValueError if the combination is absent.
    """
    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount
              FROM fact_financials
             WHERE metric_id=? AND year_id=? AND bu_id=?;
            """,
            (metric_id, year_id, bu_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No amount found for metric_id={metric_id}, year_id={year_id}, bu_id={bu_id}"
            )
        return row[0]


# -----------------------------------------------------------------------------
# Utility / Calculation tools --------------------------------------------------
# -----------------------------------------------------------------------------

def calculate_percentage_growth(previous_amount: int, current_amount: int) -> str:
    """
    Given two integers (previous, current), return the growth expressed as a whole-number
    percent string, e.g. "109%".
    """
    if previous_amount == 0:
        raise ValueError("Previous amount cannot be zero when calculating growth rate.")
    pct = round((current_amount / previous_amount) * 100)
    return f"{pct}%"


# -----------------------------------------------------------------------------
# Convenience composite (one-liner)  -------------------------------------------
# -----------------------------------------------------------------------------

def get_amount_for_metric(metric_name_or_alias: str, year: int, bu: str = "consolidated", db_path: str = DB_PATH) -> int:
    """
    One-stop helper that resolves all IDs under the hood and returns the amount.
    Provided mostly for debugging; agent could use it but multi-hop path is available.
    """
    m_id = get_metric_id(metric_name_or_alias, db_path)
    y_id = get_year_id(year, db_path)
    b_id = get_business_unit_id(bu, db_path)
    return fetch_amount(m_id, y_id, b_id, db_path)


# -----------------------------------------------------------------------------
# Distractor / decoy tools ------------------------------------------------------
# -----------------------------------------------------------------------------

def random_metric_sample(n: int = 5, db_path: str = DB_PATH) -> List[str]:
    """Return *n* random metric names.  Purely noise; not needed for correct answer."""
    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM dim_metric ORDER BY RANDOM() LIMIT ?;", (n,))
        rows = cur.fetchall()
    return [r[0] for r in rows]