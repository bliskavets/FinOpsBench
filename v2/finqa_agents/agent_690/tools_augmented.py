import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
# tools_augmented.py
# ---------------------------------------------------------------------------
# The *augmented* tool kit exposes a richer (and slightly noisier) API surface
# that mirrors the more complex schema produced by
# `synthetic_db_generator_augmented.py`.  The goal is to require the agent to
# chain multiple tool calls in order to arrive at the final answer while also
# giving it enough latitude to get “lost” in irrelevant details if it reasons
# poorly.
# ---------------------------------------------------------------------------

DB_PATH = Path(__file__).parent / "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Internal helper – run read-only SQL and return first value in the first row
# ---------------------------------------------------------------------------

def _fetch_scalar(query: str, params: Tuple) -> float:
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found at {DB_PATH.resolve()}. Did you run the "
            "synthetic_db_generator_augmented.py script?"
        )

    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None or row[0] is None:
            raise ValueError("No data returned for given parameters.")
        return float(row[0])


# ---------------------------------------------------------------------------
#  PROGRAM-LEVEL DISCOVERY TOOLS (possible distractions!)
# ---------------------------------------------------------------------------

def list_share_repurchase_program_names() -> List[str]:
    """Return **all** share repurchase programme names stored in the DB.

    The caller may later decide which specific programme is relevant to the
    question at hand.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute("SELECT name FROM share_repurchase_programs ORDER BY program_id")
        return [row[0] for row in cur.fetchall()]


def find_program_id_by_keyword(keyword: str) -> int:  # noqa: D401
    """Return the *program_id* of the first programme whose **name** contains
    *keyword* (case-insensitive).

    Example
    -------
    >>> find_program_id_by_keyword("2010")
    1
    """
    query = (
        "SELECT program_id FROM share_repurchase_programs "
        "WHERE LOWER(name) LIKE '%' || LOWER(?) || '%' ORDER BY program_id LIMIT 1"
    )
    return int(_fetch_scalar(query, (keyword,)))


# ---------------------------------------------------------------------------
#  CUMULATIVE METRIC TOOLS – answer-critical
# ---------------------------------------------------------------------------

def get_cumulative_shares_mn(program_id: int, as_of_date: str) -> float:  # noqa: D401
    """Return cumulative shares repurchased (*millions*) for *program_id* as of
    *as_of_date* (inclusive).
    """
    query = (
        "SELECT cumulative_shares_mn FROM share_repurchase_cumulative "
        "WHERE program_id = ? AND as_of_date = ? LIMIT 1"
    )
    return _fetch_scalar(query, (program_id, as_of_date))


def get_cumulative_cash_bn(program_id: int, as_of_date: str) -> float:  # noqa: D401
    """Return cumulative cash spent (*billions* USD) for *program_id* as of
    *as_of_date* (inclusive).
    """
    query = (
        "SELECT cumulative_cash_bn FROM share_repurchase_cumulative "
        "WHERE program_id = ? AND as_of_date = ? LIMIT 1"
    )
    return _fetch_scalar(query, (program_id, as_of_date))


# ---------------------------------------------------------------------------
#  UNIT-CONVERSION & SIMPLE MATH UTILITIES
# ---------------------------------------------------------------------------

def convert_bn_to_mn(amount_bn: float) -> float:  # noqa: D401
    """Convert *billions* to *millions* (1 Bn = 1 000 Mn)."""
    return amount_bn * 1_000.0


def compute_ratio_shares_per_usd(shares_mn: float, cash_mn: float) -> float:
    """Return the *raw* ratio of shares-per-USD on a million/million basis.

    Raises if *cash_mn* is zero.
    """
    if cash_mn == 0:
        raise ZeroDivisionError("Cash amount cannot be zero.")
    return shares_mn / cash_mn


def ratio_to_percentage(ratio: float, decimals: int = 1) -> str:
    """Format *ratio* as a percentage string with *decimals* decimal places."""
    pct_value = ratio * 100.0
    return f"{pct_value:.{decimals}f}%"


# ---------------------------------------------------------------------------
#  ADDITIONAL (non-essential) TOOL – potential distraction
# ---------------------------------------------------------------------------

def get_program_authorization_bn(program_id: int) -> float:
    """Return the board-authorised buy-back ceiling (*billions* USD) for the
    specified programme.
    """
    query = (
        "SELECT authorization_bn FROM share_repurchase_programs WHERE program_id = ?"
    )
    return _fetch_scalar(query, (program_id,))
