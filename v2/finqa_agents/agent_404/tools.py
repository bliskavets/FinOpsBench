import sqlite3
from typing import List, Dict

_DB_PATH = "synthetic_finance.db"  # the DB is expected to be generated beforehand by synthetic_db_generator.py


def _connect():
    """Helper that opens a read-only connection to the SQLite database."""
    # We open in read-only mode to protect the fixture ("file:" URI with "?mode=ro" is supported by SQLite)
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# TOOL 1
# ---------------------------------------------------------------------------

def get_all_instrument_names(as_of_date: str) -> List[str]:
    """Return a list with the names of every derivative instrument that existed on the given ISO date.

    Example usage
    -------------
    >>> get_all_instrument_names("2009-10-31")
    ['Interest rate swap agreements', 'Analog Devices Inc. notes', ...]
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT instrument_name
            FROM hedging_instruments
            WHERE as_of_date = ?
            ORDER BY instrument_name
            """,
            (as_of_date,),
        )
        rows = cur.fetchall()
    return [row[0] for row in rows]


# ---------------------------------------------------------------------------
# TOOL 2
# ---------------------------------------------------------------------------

def get_instrument_details(instrument_name: str) -> Dict[str, str]:
    """Return a dictionary with the stored attributes for a single instrument name.

    Keys in the dictionary:
        id                -> primary key in DB (int)
        instrument_name   -> str
        designation_type  -> str (e.g. 'fair_value', 'cash_flow', 'undesignated')
        notional_amount_million -> float (millions of USD)
        as_of_date        -> ISO date string

    Note
    ----
    If multiple rows share the same instrument_name we return *all* of them in chronological
    order inside a list.  However, for this specific synthetic dataset every name/date
    combination is unique, so callers can safely pick the first entry.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, instrument_name, designation_type, notional_amount_million, as_of_date
            FROM hedging_instruments
            WHERE instrument_name = ?
            ORDER BY as_of_date
            """,
            (instrument_name,),
        )
        rows = cur.fetchall()

    # Convert rows to list[dict]
    columns = ["id", "instrument_name", "designation_type", "notional_amount_million", "as_of_date"]
    results = [dict(zip(columns, row)) for row in rows]

    if not results:
        raise ValueError(f"No instrument found with name '{instrument_name}'.")

    # When a single record, return it directly, else return list for completeness
    return results[0] if len(results) == 1 else results


# ---------------------------------------------------------------------------
# TOOL 3
# ---------------------------------------------------------------------------

def get_notional_amount_million(instrument_id: int) -> float:
    """Given an instrument ID, return its notional amount in millions of USD."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT notional_amount_million
            FROM hedging_instruments
            WHERE id = ?
            """,
            (instrument_id,),
        )
        row = cur.fetchone()

    if row is None:
        raise ValueError(f"Instrument with id {instrument_id} not found.")
    return float(row[0])


__all__ = [
    "get_all_instrument_names",
    "get_instrument_details",
    "get_notional_amount_million",
]