import sqlite3
from typing import Dict, Any

DB_PATH = "synthetic_finance.db"  # Default location created by synthetic_db_generator.py

# ---------------------------------------------------------------------------
# Helper utilities (not exposed to the agent)
# ---------------------------------------------------------------------------

def _fetch_row(year: int, db_path: str = DB_PATH) -> Dict[str, Any]:
    """Internal helper to retrieve a single row for a given year from the DB."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row  # Allows name‐based access
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT * FROM gross_unrecognized_tax_benefits WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No record found for year {year} in database {db_path}")
        # Convert sqlite Row to normal dict
        return {k: row[k] for k in row.keys()}
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Public tools (available to the agent)
# ---------------------------------------------------------------------------

def get_tax_benefit_record(year: int) -> Dict[str, Any]:
    """
    Retrieve the full record of gross unrecognized tax benefits for a specific year.

    Parameters
    ----------
    year : int
        The fiscal year to retrieve (e.g., 2012).

    Returns
    -------
    Dict[str, Any]
        A dictionary that contains all columns for that year such as
        'beginning_balance', 'inc_prior_year', 'dec_prior_year',
        'inc_current_year', 'dec_settlements', 'dec_expiration',
        and 'ending_balance'.  Example output:
        {
            'year': 2012,
            'beginning_balance': 1375,
            'inc_prior_year': 340,
            ...,
            'ending_balance': 2062
        }
    """
    return _fetch_row(year)


def get_numeric_field(record: Dict[str, Any], field_name: str) -> float:
    """
    Extract a single numeric field from the provided tax-benefit record.

    This helper allows an agent to pick just one metric (e.g., the
    'ending_balance') after obtaining the full record.

    Parameters
    ----------
    record : Dict[str, Any]
        A dictionary that was returned from `get_tax_benefit_record`.
    field_name : str
        The key name to extract (case sensitive, e.g., 'ending_balance').

    Returns
    -------
    float
        The numeric value stored under that key.
    """
    if field_name not in record:
        raise KeyError(f"Field '{field_name}' not present in the supplied record.")
    return float(record[field_name])


def subtract(value_a: float, value_b: float) -> float:
    """
    Compute the arithmetic difference between two numbers (value_a - value_b).

    This utility lets an agent perform the final arithmetic once the relevant
    numeric figures have been gathered.
    """
    return value_a - value_b
