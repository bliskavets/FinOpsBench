import sqlite3
from pathlib import Path
from typing import List, Dict, Optional

"""
Augmented toolset for interacting with the synthetic finance database produced by
`synthetic_db_generator_augmented.py`.

The goal is to expose higher-level, task-oriented helpers instead of giving the
agent raw SQL access.  The helpers have purposely been designed so that the
answer can be reached only after more than one hop (e.g. obtain expense –> pick
relevant share position –> convert units –> divide), while also adding some
irrelevant / potentially misleading tools to increase the complexity of the
environment.
"""

DB_FILENAME = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# INTERNAL – helpers
# ---------------------------------------------------------------------------

def _get_connection(db_path: Optional[str] = None):
    """Return a *read-only* SQLite connection to the synthetic database."""
    db_path = Path(db_path or DB_FILENAME)
    if not db_path.exists():
        raise FileNotFoundError(
            f"Synthetic finance database not found at {db_path.resolve()}. "
            "Have you executed the database generator?"
        )
    return sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro&immutable=1", uri=True)


# ---------------------------------------------------------------------------
# TOOL: get_expense_amount
# ---------------------------------------------------------------------------

def get_expense_amount(award_name: str, report_date: str, expense_type: str = "unrecognised", *, db_path: str = None) -> float:
    """Return the total expense amount (USD) for a given award on a given date.

    Parameters
    ----------
    award_name : str
        Award programme name (e.g. "performance_retention").
    report_date : str
        Report date in ISO format (YYYY-MM-DD).
    expense_type : str, default "unrecognised"
        Type of expense to retrieve (e.g. recognised / unrecognised).
    db_path : str, optional
        Path to the database.  Defaults to the environment DB.

    Returns
    -------
    float
        Amount in *plain* USD (not millions).
    """
    query = """
    SELECT ee.amount_usd
      FROM expense_entries ee
      JOIN award_types  a  ON a.id  = ee.award_type_id
      JOIN report_dates d  ON d.id  = ee.report_date_id
     WHERE a.name   = ?
       AND d.date_iso = ?
       AND ee.expense_type = ?
    """
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(query, (award_name, report_date, expense_type))
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No {expense_type} expense record for award '{award_name}' on {report_date}."
            )
        return float(row[0])


# ---------------------------------------------------------------------------
# TOOL: get_share_positions
# ---------------------------------------------------------------------------

def get_share_positions(award_name: str, report_date: str, *, db_path: str = None) -> List[Dict]:
    """Fetch *all* share position rows for the specified award & date.

    Returns a list of dictionaries, each having the keys: ``shares`` (float)
    and ``unit`` (str – one of "units", "thousand", "million").  The presence
    of multiple rows (with different units) is intentional – the agent has to
    pick the correct one or convert appropriately using ``convert_shares``.
    """
    query = """
    SELECT sp.shares, sp.unit
      FROM share_positions sp
      JOIN award_types  a  ON a.id  = sp.award_type_id
      JOIN report_dates d  ON d.id  = sp.report_date_id
     WHERE a.name = ?
       AND d.date_iso = ?
    """
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(query, (award_name, report_date))
        rows = cur.fetchall()
        if not rows:
            raise ValueError(
                f"No share positions found for award '{award_name}' on {report_date}."
            )
        return [{"shares": float(r[0]), "unit": r[1]} for r in rows]


# ---------------------------------------------------------------------------
# TOOL: convert_shares
# ---------------------------------------------------------------------------

_UNIT_FACTORS = {
    "units": 1,
    "thousand": 1_000,
    "million": 1_000_000,
}

def convert_shares(value: float, from_unit: str, to_unit: str = "units") -> float:
    """Convert share count between different magnitude units.

    Example
    -------
    >>> convert_shares(1060, "thousand", "units")  # 1,060,000
    1060000.0
    """
    if from_unit not in _UNIT_FACTORS or to_unit not in _UNIT_FACTORS:
        raise ValueError("Units must be one of: units / thousand / million")
    # First normalise to single units, then to target
    units = value * _UNIT_FACTORS[from_unit]
    return units / _UNIT_FACTORS[to_unit]


# ---------------------------------------------------------------------------
# TOOL: usd_per_share
# ---------------------------------------------------------------------------

def usd_per_share(total_usd: float, number_of_shares_units: float) -> float:
    """Compute USD per share.  A tiny helper as some models struggle with long chains."""
    if number_of_shares_units == 0:
        raise ZeroDivisionError("Cannot divide by zero shares.")
    return total_usd / number_of_shares_units


# ---------------------------------------------------------------------------
# (Distractor) TOOL: get_random_financial_quote
# ---------------------------------------------------------------------------

_QUOTES = [
    "Bulls make money, bears make money, pigs get slaughtered.",
    "The four most dangerous words in investing are: This time it's different.",
    "Price is what you pay. Value is what you get.",
]

def get_random_financial_quote() -> str:
    """Return a random – totally irrelevant – investing quote to distract the agent."""
    import random
    return random.choice(_QUOTES)


# ---------------------------------------------------------------------------
# Public exports
# ---------------------------------------------------------------------------

__all__ = [
    "get_expense_amount",
    "get_share_positions",
    "convert_shares",
    "usd_per_share",
    "get_random_financial_quote",
]