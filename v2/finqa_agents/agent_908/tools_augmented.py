import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
A richer set of abstractions built on top of the *augmented* synthetic database
(schema defined in `synthetic_db_generator_augmented.py`).  The idea is that an
agent will have to compose several of these tools in order to retrieve the two
numerical figures that are ultimately needed to answer the question.

Database recap (for reference):
    instruments(id PK, name UNIQUE, category)
    dates(id PK, date_text UNIQUE)
    instrument_values(instrument_id FK, date_id FK, value, PRIMARY KEY(instrument_id, date_id))

Only read-only access is exposed.  There is **no** generic SQL execution tool –
all data retrieval must happen through the typed helper functions below.
"""

DB_PATH = Path("synthetic_finance.db")


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _get_ro_connection():
    """Return a *read-only* SQLite connection to the finance DB."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Tools exposed to the agent
# ---------------------------------------------------------------------------

def list_all_instruments() -> List[str]:
    """Return the *names* of every instrument recorded in the warehouse."""
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM instruments ORDER BY name")
        return [row[0] for row in cur.fetchall()]


def get_instrument_id_by_name(name: str) -> int:
    """Translate an *instrument name* into its internal numeric id."""
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM instruments WHERE name = ?", (name,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Instrument '{name}' not found in database")
        return int(row[0])


def list_available_dates() -> List[str]:
    """Return every date string that exists in the warehouse (sorted)."""
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT date_text FROM dates ORDER BY date_text")
        return [row[0] for row in cur.fetchall()]


def get_date_id_by_text(date_text: str) -> int:
    """Translate a *date string* (e.g. "12/31/2013") to its numeric id."""
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM dates WHERE date_text = ?", (date_text,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Date '{date_text}' not present in warehouse")
        return int(row[0])


def get_instrument_value_by_ids(instrument_id: int, date_id: int) -> float:
    """Return the numeric *value* for (instrument_id, date_id) pair."""
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value
            FROM instrument_values
            WHERE instrument_id = ? AND date_id = ?
            """,
            (instrument_id, date_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No value recorded for instrument_id={instrument_id} on date_id={date_id}"
            )
        return float(row[0])


def calculate_percentage_change(start_value: float, end_value: float) -> int:
    """Return rounded percentage change from *start_value* to *end_value*."""
    if start_value == 0:
        raise ZeroDivisionError("start_value cannot be zero when computing percentage change")
    pct = (end_value - start_value) / start_value * 100.0
    return round(pct)


# ---------------------------------------------------------------------------
# Additional (potentially distracting) helper tools
# ---------------------------------------------------------------------------

def get_value_for_instrument_on_date(name: str, date_text: str) -> float:
    """
    Convenience wrapper that combines *two* lookup steps (name → id and
    date_text → id) followed by a value fetch.  This shortcut is provided for
    completeness but *still* requires the caller to know the exact instrument
    name and date string.
    """
    inst_id = get_instrument_id_by_name(name)
    date_id = get_date_id_by_text(date_text)
    return get_instrument_value_by_ids(inst_id, date_id)


def compute_average_value_over_period(name: str, date_texts: List[str]) -> float:
    """
    Return the arithmetic mean of the instrument's value across several date
    snapshots.  This is *not* required for the original question but may serve
    as a potential distraction for less disciplined agents.
    """
    values: List[float] = [get_value_for_instrument_on_date(name, d) for d in date_texts]
    return sum(values) / len(values) if values else float("nan")
