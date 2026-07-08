import sqlite3
from typing import List, Union

"""tools_augmented.py
A richer toolset built on top of the *augmented* synthetic_finance.db created in
step-5 (synthetic_db_generator_augmented.py).

The toolbox intentionally breaks down what was a one-hop query in the minimal
environment into several smaller hops so that an autonomous agent must chain
calls together to reach the final answer.  A handful of additional, completely
irrelevant helper functions are also exposed to increase the branching factor
of the search space.
"""

DB_PATH: str = "synthetic_finance.db"  # default location

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple = ()) -> Union[int, float, str, None]:
    """Execute *query* expecting a single scalar result (first column)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    """Execute *query* and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# TOOLS EXPOSED TO THE AGENT
# ---------------------------------------------------------------------------


def find_segment_id(segment_code: str) -> int:
    """Return the *numeric* id of the business segment identified by *segment_code*.

    Parameters
    ----------
    segment_code : str
        Short, lower-case identifier such as "gfs" or "total consolidated revenues".

    Returns
    -------
    int
        Internal numeric id of the segment as stored in the database.  If the
        segment does not exist, returns -1.
    """
    seg_id = _fetch_one(
        "SELECT id FROM segments WHERE lower(code) = lower(?)", (segment_code,)
    )
    return int(seg_id) if seg_id is not None else -1


def get_revenue_for_segment_id(segment_id: int, year: int) -> float:
    """Retrieve revenue *amount* for a given *segment_id* and *year*.

    This function operates on the numeric id so that an agent has to combine it
    with `find_segment_id` first – creating a two-hop pathway.
    """
    amount = _fetch_one(
        """
        SELECT amount FROM revenues
        WHERE segment_id = ? AND fiscal_year = ?
        """,
        (segment_id, year),
    )
    return float(amount) if amount is not None else 0.0


def calculate_percentage(part: float, whole: float, rounding: int = 0) -> str:
    """Express *part* as a percentage of *whole* and format it as a string.

    Parameters
    ----------
    part : float
        Numerator value.
    whole : float
        Denominator value.
    rounding : int, default 0
        Number of decimal places to keep.  By default the value is rounded to
        the nearest integer.

    Returns
    -------
    str
        Formatted percentage such as "46%" or "12.5%".
    """
    if whole == 0:
        return "0%"
    pct = (part / whole) * 100
    fmt = f"{{:.{rounding}f}}%" if rounding > 0 else "{:.0f}%"
    return fmt.format(round(pct, rounding))

# ---------------------------------------------------------------------------
# Distractor / supplementary tools – not needed for the gold plan
# ---------------------------------------------------------------------------

def list_all_segment_codes() -> List[str]:
    """Return a list with the *codes* of every segment in the database."""
    rows = _fetch_all("SELECT code FROM segments ORDER BY code")
    return [r[0] for r in rows]


def get_fx_rate(year: int, currency: str) -> float:
    """Return the FX rate for *currency* vis-à-vis USD for a given *year*.
    Completely irrelevant to the main question – added as noise.
    """
    rate = _fetch_one(
        "SELECT rate_to_usd FROM fx_rates WHERE year = ? AND currency = ?",
        (year, currency.upper()),
    )
    return float(rate) if rate is not None else 0.0


def get_regional_revenue(segment_code: str, region: str, year: int) -> float:
    """Return regional revenue for a *segment_code* in *region* for *year*.
    Noise function – NOT required for the correct answer.
    """
    seg_id = find_segment_id(segment_code)
    if seg_id == -1:
        return 0.0
    amount = _fetch_one(
        """
        SELECT amount FROM regional_revenues
        WHERE segment_id = ? AND region = ? AND fiscal_year = ?
        """,
        (seg_id, region.upper(), year),
    )
    return float(amount) if amount is not None else 0.0
