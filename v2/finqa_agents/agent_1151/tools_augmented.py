import sqlite3
import os
import functools
from typing import Optional, Union

"""
tools_augmented.py
===================
Higher-level helper functions (“tools”) that sit on top of the *augmented* 
synthetic database produced by `synthetic_db_generator_augmented.py`.

All tools are deliberately granular so that an agent has to chain several of
them to reach the final answer.  Additional, non-essential tools are also
exposed – they behave correctly but do **not** help answering the target
question and may therefore act as red-herrings.
"""

# ---------------------------------------------------------------------------
# Configuration – database path is obtained from env-var so that the harness
# can relocate the DB easily if needed.
# ---------------------------------------------------------------------------
DB_FILE = os.getenv("SYNTHETIC_FIN_DB", "synthetic_finance.db")


# ---------------------------------------------------------------------------
# Internal helper – supply a fresh read-only connection to every call so that
# tools remain effectively stateless and side-effect free.
# ---------------------------------------------------------------------------

def _with_connection(func):
    """Decorator that injects a SQLite connection as first arg ((conn))."""

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        if not os.path.exists(DB_FILE):
            raise FileNotFoundError(
                f"Database file '{DB_FILE}' not found. Have you run the "
                "synthetic_db_generator_augmented.py script yet?"
            )
        # Opening read-only (URI mode) guards against accidental writes
        conn = sqlite3.connect(f"file:{DB_FILE}?mode=ro", uri=True)
        try:
            result = func(conn, *args, **kwargs)
        finally:
            conn.close()
        return result

    return wrapper


# ---------------------------------------------------------------------------
# TOOL 1 – Look-up financial item id by name
# ---------------------------------------------------------------------------

@_with_connection
def get_financial_item_id(conn: sqlite3.Connection, item_name: str) -> int:
    """
    Translate a *human readable* financial item name (e.g. "Accumulated "
    "Amortisation") to its surrogate **item_id** as stored in the database.
    """
    cur = conn.cursor()
    cur.execute(
        "SELECT item_id FROM financial_items WHERE item_name = ?;", (item_name,)
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Financial item '{item_name}' not found in DB.")
    return row[0]


# ---------------------------------------------------------------------------
# TOOL 2 – Retrieve yearly monetary amount (thousands of dollars)
# ---------------------------------------------------------------------------

@_with_connection
def get_yearly_amount_thousands(
    conn: sqlite3.Connection, *, year: int, item_id: int
) -> int:
    """
    Obtain the *amount* expressed in **thousands of dollars** that corresponds
    to a given *(year, item_id)* pair.
    """
    cur = conn.cursor()
    cur.execute(
        "SELECT amount_thousands FROM yearly_amounts WHERE year = ? AND item_id = ?;",
        (year, item_id),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No amount stored for year={year}, item_id={item_id}.")
    return row[0]


# ---------------------------------------------------------------------------
# TOOL 3 – Unit conversion using currency_units dimension
# ---------------------------------------------------------------------------

@_with_connection
def convert_units(
    conn: sqlite3.Connection,
    amount: Union[int, float],
    *,
    from_unit: str,
    to_unit: str,
    rounding: Optional[int] = 1,
) -> float:
    """
    Generic converter between *thousands* and *millions* using the ratios stored
    in `currency_units` table.

    Args:
        amount (int|float): numeric value to convert.
        from_unit (str):  source unit  – expected 'thousands' or 'millions'.
        to_unit   (str):  target unit  – likewise.
        rounding  (int|None): number of decimals for rounding; `None` means no
                              rounding.
    Returns:
        float: converted value.
    """
    cur = conn.cursor()
    cur.execute("SELECT factor FROM currency_units WHERE unit = ?;", (from_unit,))
    row_from = cur.fetchone()
    cur.execute("SELECT factor FROM currency_units WHERE unit = ?;", (to_unit,))
    row_to = cur.fetchone()
    if row_from is None or row_to is None:
        raise ValueError("Unknown currency unit supplied to convert_units().")

    factor_from = row_from[0]
    factor_to = row_to[0]

    # First, convert *amount* into raw dollars, then into target unit
    amount_in_dollars = amount * factor_from
    converted = amount_in_dollars / factor_to

    if rounding is not None:
        converted = round(converted, rounding)
    return converted


# ---------------------------------------------------------------------------
# TOOL 4 – Map amortisation schedule description to id
# ---------------------------------------------------------------------------

@_with_connection
def get_amortisation_schedule_id(conn: sqlite3.Connection, description: str) -> int:
    """Return **schedule_id** for a given schedule *description*."""
    cur = conn.cursor()
    cur.execute(
        "SELECT schedule_id FROM amortisation_schedules WHERE description = ?;",
        (description,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Amortisation schedule '{description}' not found.")
    return row[0]


# ---------------------------------------------------------------------------
# TOOL 5 – Get amortisation expense (millions of dollars) for a schedule/year
# ---------------------------------------------------------------------------

@_with_connection
def get_amortisation_expense_millions(
    conn: sqlite3.Connection, *, schedule_id: int, year: int
) -> float:
    """
    Retrieve the **expense_millions** stored in the amortisation schedule for a
    particular fiscal year.
    """
    cur = conn.cursor()
    cur.execute(
        "SELECT expense_millions FROM amortisation_schedule_details "
        "WHERE schedule_id = ? AND year = ?;",
        (schedule_id, year),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No amortisation figure for schedule_id={schedule_id}, year={year}."
        )
    return float(row[0])


# ---------------------------------------------------------------------------
# TOOL 6 – Simple arithmetic adder (kept as helper so that agent need not do 
#          calculations internally).
# ---------------------------------------------------------------------------

def add_numbers(a: Union[int, float], b: Union[int, float]) -> float:
    """Return the arithmetic sum of *a* and *b*."""

    return a + b


# ---------------------------------------------------------------------------
# EXTRA / DISTRACTOR TOOLS  – These do not help with the answer but provide 
#                             plausible avenues to explore.
# ---------------------------------------------------------------------------

@_with_connection
def list_financial_items(conn: sqlite3.Connection) -> list:
    """Return a list of all financial item names present in the DB."""
    cur = conn.cursor()
    cur.execute("SELECT item_name FROM financial_items ORDER BY item_name;")
    return [row[0] for row in cur.fetchall()]


@_with_connection
def list_amortisation_schedules(conn: sqlite3.Connection) -> list:
    """Return descriptions of every amortisation schedule in the database."""
    cur = conn.cursor()
    cur.execute("SELECT description FROM amortisation_schedules ORDER BY description;")
    return [row[0] for row in cur.fetchall()]

