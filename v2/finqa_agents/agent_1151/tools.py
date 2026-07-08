import sqlite3, os, functools

DB_FILE = os.getenv("SYNTHETIC_FIN_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Helper – open connection lazily (so every tool call creates & closes its own
# connection, keeping the functions side-effect free from each other).
# ---------------------------------------------------------------------------

def _with_connection(func):
    """Decorator that supplies a fresh sqlite connection to the wrapped func."""

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        if not os.path.exists(DB_FILE):
            raise FileNotFoundError(
                f"Expected database file '{DB_FILE}' was not found. "
                "Make sure synthetic_db_generator.py has been executed first."
            )
        conn = sqlite3.connect(DB_FILE)
        try:
            result = func(conn, *args, **kwargs)
        finally:
            conn.close()
        return result

    return wrapper

# ---------------------------------------------------------------------------
# TOOL 1 – Raw accumulated amortisation (thousands of dollars)
# ---------------------------------------------------------------------------

@_with_connection
def get_accumulated_amortization_thousands(conn: sqlite3.Connection, year: int) -> int:
    """
    Retrieve the accumulated amortisation **balance** (in thousands of dollars)
    that the company had recognised by the end of the given fiscal *year*.

    Args:
        year (int): The fiscal year whose closing balance is requested.

    Returns:
        int: Amount in *thousands* of dollars. Example: 646560 means
             $646,560,000.
    """
    cur = conn.cursor()
    cur.execute(
        "SELECT amount_thousands FROM accumulated_amortization WHERE year = ?;",
        (year,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No accumulated amortisation recorded for year {year}.")
    return row[0]

# ---------------------------------------------------------------------------
# TOOL 2 – Convert thousands → millions
# ---------------------------------------------------------------------------

def convert_thousands_to_millions(amount_thousands: int) -> float:
    """
    Convenience calculator. Takes a value expressed in *thousands* of dollars
    and converts it to *millions* of dollars (rounded to one decimal place).

    Example:
        646560  →  646.6
    """
    return round(amount_thousands / 1000, 1)

# ---------------------------------------------------------------------------
# TOOL 3 – Forecasted amortisation expense (already in millions)
# ---------------------------------------------------------------------------

@_with_connection
def get_amortization_expense_millions(conn: sqlite3.Connection, year: int) -> float:
    """
    Fetch the *forecasted* amortisation expense for the specified future year.
    The amount is stored directly in millions of dollars.

    Args:
        year (int): Year for which the expense forecast is required (e.g. 2006).

    Returns:
        float: Expense in millions of dollars. Example: 183.6
    """
    cur = conn.cursor()
    cur.execute(
        "SELECT expense_millions FROM amortization_forecast WHERE year = ?;",
        (year,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No amortisation forecast found for year {year}.")
    return float(row[0])

# ---------------------------------------------------------------------------
# TOOL 4 – Simple adder to combine two monetary figures
# ---------------------------------------------------------------------------

def add_numbers(a: float, b: float) -> float:
    """
    Return the arithmetic sum of *a* and *b*.
    Provided as a tiny helper so that an agent can chain tool calls without
    having to perform calculations internally.
    """
    return a + b
