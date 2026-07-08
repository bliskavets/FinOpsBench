import os
import sqlite3
from typing import List, Union, Dict, Any

# ---------------------------------------------------------------------------
# Configuration – where the SQLite DB lives.  The evaluator may override this
# at runtime via the FINANCE_DB_PATH env-var.
# ---------------------------------------------------------------------------
DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")


# ---------------------------------------------------------------------------
# Internal helper to open a read-only connection (NOT exposed to the agent).
# ---------------------------------------------------------------------------

def _get_connection():
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Database '{DB_PATH}' not found.  Have you generated it via "
            "synthetic_db_generator_augmented.py?"
        )
    # read-only URI prevents accidental writes by a rogue agent
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
#   TOOLS (public API that the agent sees)
# ---------------------------------------------------------------------------

def list_all_repayment_schedules() -> List[str]:
    """Return the *names* of every repayment schedule stored in the database.

    This is a generic discovery helper.  It is **not** strictly required for
    the optimal solution path, but provides extra breadth so that an uninformed
    agent might explore irrelevant options as well.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM repayment_schedules ORDER BY name")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_schedule_id_by_name(name: str) -> int:
    """Map a repayment schedule *name* to its internal numeric identifier.

    Parameters
    ----------
    name : str
        The textual name of the schedule (e.g. "principal_repayments").

    Returns
    -------
    int
        The auto-increment `id` that uniquely identifies the schedule inside
        the `repayments` table.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM repayment_schedules WHERE name = ?", (name,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown schedule name: {name}")
    return int(row[0])


def get_repayment_amount_usd(schedule_id: int, year: Union[int, str]) -> int:
    """Return the repayment *amount* (in raw USD) for a given year & schedule.

    The amounts are stored in *dollars* (not thousands).  The caller might want
    to convert units using the `convert_usd_to_thousands` helper.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """SELECT amount
               FROM repayments
               WHERE schedule_id = ? AND year = ?""",
            (schedule_id, str(year)),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No repayment found for schedule_id={schedule_id} & year={year}."
        )
    return int(row[0])


def convert_usd_to_thousands(amount_usd: int) -> int:
    """Convert a value expressed in US dollars to *thousands* of dollars.

    The function divides by 1,000 and rounds to the nearest integer (simple
    floor division).  All numbers in the database are multiples of 1,000 so the
    conversion is exact.
    """
    return amount_usd // 1_000


def calculate_change(amount_earlier: int, amount_later: int) -> int:
    """Return the difference *amount_earlier – amount_later*.

    Provided as a separate arithmetic tool to force multi-step solutions.
    """
    return amount_earlier - amount_later

# ---------------------------------------------------------------------------
#   DECOY / DISTRACTION TOOLS – irrelevant to the correct answer
# ---------------------------------------------------------------------------

def get_interest_rate_bps(year: Union[int, str]) -> int:
    """Fetch the (irrelevant) interest rate for the specified year in basis pts."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT rate_bps FROM interest_rates WHERE year = ?", (str(year),))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No interest-rate data for year {year}.")
    return int(row[0])


def get_capex_forecast_usd(year: Union[int, str]) -> int:
    """Return capital-expenditure forecast (USD) – purely a distraction."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT amount FROM capex_forecasts WHERE year = ?", (str(year),))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No capex forecast for year {year}.")
    return int(row[0])


# ---------------------------------------------------------------------------
# Tool registry – makes life easier for the agent-wrapper.
# ---------------------------------------------------------------------------
ALL_TOOLS = [
    list_all_repayment_schedules,
    get_schedule_id_by_name,
    get_repayment_amount_usd,
    convert_usd_to_thousands,
    calculate_change,
    # Decoy tools
    get_interest_rate_bps,
    get_capex_forecast_usd,
]
