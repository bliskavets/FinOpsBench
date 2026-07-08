import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"  # SQLite DB created by synthetic_db_generator_augmented.py


# ---------------------------------------------------------------------------
#                           INTERNAL DB CONNECTION
# ---------------------------------------------------------------------------

def _connect_readonly():
    """Return a read-only SQLite connection to the synthetic database."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
#                                TOOLING API
# ---------------------------------------------------------------------------

def list_repurchase_programs_by_approval_year(year: int) -> List[Tuple[int, str]]:
    """Return all share-repurchase programs approved in *year*.

    Parameters
    ----------
    year : int
        Calendar year of the board authorisation (e.g. 2016).

    Returns
    -------
    List[Tuple[int, str]]
        A list of ``(program_id, program_name)`` tuples sorted by approval date.
    """
    with _connect_readonly() as conn:
        cur = conn.execute(
            """
            SELECT id, program_name
            FROM   repurchase_programs
            WHERE  approval_date LIKE ?
            ORDER BY approval_date ASC;
            """,
            (f"{year}-%",),
        )
        return [(int(r[0]), str(r[1])) for r in cur.fetchall()]


def list_transactions_for_program(
    program_id: int, start_date: str, end_date: str
) -> List[Tuple[str, int, float]]:
    """Return transactions executed under *program_id* in the inclusive
    ``[start_date, end_date]`` window.

    Dates must be supplied as ISO strings ``YYYY-MM-DD``.

    Returns
    -------
    List[Tuple[str, int, float]]
        Each tuple = ``(trade_date, shares, price)``.
    """
    with _connect_readonly() as conn:
        cur = conn.execute(
            """
            SELECT trade_date, shares, price
            FROM   repurchase_transactions
            WHERE  program_id = ?
              AND  trade_date BETWEEN ? AND ?
            ORDER BY trade_date ASC;
            """,
            (program_id, start_date, end_date),
        )
        return [(str(r[0]), int(r[1]), float(r[2])) for r in cur.fetchall()]


def sum_transaction_costs(transactions: List[Tuple[str, int, float]]) -> float:
    """Return the aggregate cash outflow (USD) for *transactions*.

    Each element in *transactions* must be a 3-tuple ``(date, shares, price)``.
    """
    total = 0.0
    for _date, shares, price in transactions:
        total += shares * price
    return total


def dollars_to_millions(amount: float) -> float:
    """Convert a figure in USD to millions of USD."""
    return amount / 1_000_000.0


# ---------------------------------------------------------------------------
#                        DISTRACTOR / NON-ESSENTIAL TOOLS
# ---------------------------------------------------------------------------

def list_withheld_share_transactions(start_date: str, end_date: str) -> List[Tuple[str, int, float]]:
    """Return share-withholding transactions (non-repurchase) in the date range.
    These transactions do *not* affect treasury-stock accounting the same way
    as market repurchases but are included here to enlarge the search space.
    """
    with _connect_readonly() as conn:
        cur = conn.execute(
            """
            SELECT txn_date, shares, price
            FROM   withheld_share_transactions
            WHERE  txn_date BETWEEN ? AND ?
            ORDER BY txn_date ASC;
            """,
            (start_date, end_date),
        )
        return [(str(r[0]), int(r[1]), float(r[2])) for r in cur.fetchall()]